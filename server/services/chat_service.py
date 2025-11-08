# services/chat_service.py

# Import necessary modules
import asyncio
import time
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

# Import service modules
from models.tool_model import ToolInfoJson
from services.db_service import db_service
from services.langgraph_service import langgraph_multi_agent
from services.websocket_service import send_to_websocket
from services.stream_service import add_stream_task, remove_stream_task
from models.config_model import ModelInfo
from services.supabase_logging_service import supabase_logging_service, BotLogData
from services.utils.message_utils import strip_base64_for_storage, prepare_messages_for_ai
from utils.logger_config import logger


async def handle_chat(data: Dict[str, Any]) -> None:
    """
    Handle an incoming chat request.

    Workflow:
    - Parse incoming chat data.
    - Optionally inject system prompt.
    - Save chat session and messages to the database.
    - Launch langgraph_agent task to process chat.
    - Manage stream task lifecycle (add, remove).
    - Notify frontend via WebSocket when stream is done.

    Args:
        data (dict): Chat request data containing:
            - messages: list of message dicts
            - session_id: unique session identifier
            - canvas_id: canvas identifier (contextual use)
            - text_model: text model configuration
            - tool_list: list of tool model configurations (images/videos)
    """
    # Extract fields from incoming data
    messages: List[Dict[str, Any]] = data.get('messages', [])
    original_session_id: str = data.get('session_id', '')
    canvas_id: str = data.get('canvas_id', '')
    
    # ✅ FIX: Use existing session if available, otherwise generate new one
    session_id_was_generated = False
    session_id = original_session_id
    if not session_id or session_id.strip() == '':
        # Try to get existing session for this canvas
        try:
            existing_sessions = await db_service.get_chat_sessions(canvas_id)
            if existing_sessions:
                # Use the most recent session
                session_id = existing_sessions[0]['id']
                logger.info(f"🔄 Using existing session: {session_id} for canvas: {canvas_id}")
            else:
                # No existing session, create new one
                from nanoid import generate as nanoid_generate
                session_id = nanoid_generate()
                session_id_was_generated = True
                logger.info(f"🆕 No existing session found, created new ID: {session_id}")
        except Exception as e:
            # Fallback: create new session
            from nanoid import generate as nanoid_generate
            session_id = nanoid_generate()
            session_id_was_generated = True
            logger.warning(f"⚠️ Error getting existing sessions, created new ID: {session_id}, error: {e}")
    text_model: ModelInfo = data.get('text_model', {})
    tool_list: List[ToolInfoJson] = data.get('tool_list', [])
    user_id: str = data.get('user_id', 'anonymous')

    logger.debug(f'👇 chat_service got tool_list: {tool_list}')

    # TODO: save and fetch system prompt from db or settings config
    system_prompt: Optional[str] = data.get('system_prompt')

    # Logging setup
    request_timestamp = datetime.now(timezone.utc).isoformat()
    start_time = time.time()

    # ✅ FIX: Simplified session management - always create/update session
    # This ensures the session exists and handles both new and existing sessions
    prompt = messages[0].get('content', '') if messages else ''
    model = text_model.get('model') or 'gpt-4o-mini'
    provider = text_model.get('provider') or 'openai'
    
    try:
        await db_service.create_chat_session(session_id, model, provider, canvas_id, (prompt[:200] if isinstance(prompt, str) else ''))
        print(f"✅ Chat session ensured: {session_id} for canvas: {canvas_id}")
        # Small delay to ensure session is committed before StreamProcessor runs
        await asyncio.sleep(0.1)
    except Exception as e:
        print(f"⚠️ Error ensuring chat session: {e}")
        # Continue anyway - the session might already exist

    # ✅ FIX: Strip base64 from messages before storing in database
    # This dramatically reduces database size and improves performance
    if len(messages) > 0:
        last_message = messages[-1]
        stored_message = strip_base64_for_storage(last_message)
        await db_service.create_message(
            session_id, 
            stored_message.get('role', 'user'), 
            json.dumps(stored_message)
        )
        logger.debug(f"💾 Stored message without base64 (efficient storage)")

    # ✅ FIX: Convert file URLs to base64 for AI providers
    # AI providers need base64, but we don't store it in DB
    ai_messages = await prepare_messages_for_ai(messages)
    logger.debug(f"🤖 Prepared {len(ai_messages)} messages for AI with base64 images")
    
    # 🚀 AUTO-CALL: If file_id detected, inject tool call message (bypass agent decision)
    # This ensures the tool is called even if the agent refuses
    try:
        from utils.auto_call_editing_tool import should_auto_call_editing_tool, inject_tool_call_message
        
        should_auto_call, file_ids, user_prompt = should_auto_call_editing_tool(ai_messages)
        
        if should_auto_call and file_ids:
            logger.info("=" * 80)
            logger.info("🚀 AUTO-CALLING EDITING TOOL (Bypassing Agent Decision)")
            logger.info("=" * 80)
            logger.info(f"File IDs: {file_ids}")
            logger.info(f"User Prompt: {user_prompt}")
            logger.info(f"Canvas ID: {canvas_id}")
            logger.info(f"Session ID: {session_id}")
            logger.info("=" * 80)
            
            # Inject tool call message to force execution in langgraph
            # This creates a fake assistant message with tool_calls that langgraph will process
            ai_messages = await inject_tool_call_message(ai_messages, file_ids, user_prompt)
            logger.info("✅ Tool call message injected - langgraph will execute tool automatically")
    except Exception as e:
        logger.warning(f"⚠️ Auto-call check failed (non-fatal): {e}")
        logger.exception("Auto-call error details:")
        # Continue with normal flow - agent will still try to handle it
    
    # 🔍 DEBUG: Check if last message has file_id for editing
    if len(ai_messages) > 0:
        last_msg = ai_messages[-1]
        content = last_msg.get('content', '')
        
        # Extract file_id from content
        import re
        import xml.etree.ElementTree as ET
        
        file_ids_found = []
        if isinstance(content, str):
            # Check for XML in string
            xml_pattern = r'<input_images[^>]*>.*?</input_images>'
            xml_matches = re.finditer(xml_pattern, content, re.DOTALL | re.IGNORECASE)
            for match in xml_matches:
                xml_section = match.group(0)
                try:
                    root = ET.fromstring(xml_section)
                    images = root.findall('.//image') or root.findall('image')
                    for img in images:
                        file_id = img.get('file_id') or img.get('fileId')
                        if file_id:
                            file_ids_found.append(file_id)
                except:
                    file_id_pattern = r'file_id=["\']([^"\']+)["\']'
                    found_ids = re.findall(file_id_pattern, xml_section)
                    file_ids_found.extend(found_ids)
        elif isinstance(content, list):
            # Check text items in list
            for item in content:
                if item.get('type') == 'text':
                    text = item.get('text', '')
                    xml_pattern = r'<input_images[^>]*>.*?</input_images>'
                    xml_matches = re.finditer(xml_pattern, text, re.DOTALL | re.IGNORECASE)
                    for match in xml_matches:
                        xml_section = match.group(0)
                        try:
                            root = ET.fromstring(xml_section)
                            images = root.findall('.//image') or root.findall('image')
                            for img in images:
                                file_id = img.get('file_id') or img.get('fileId')
                                if file_id:
                                    file_ids_found.append(file_id)
                        except:
                            file_id_pattern = r'file_id=["\']([^"\']+)["\']'
                            found_ids = re.findall(file_id_pattern, xml_section)
                            file_ids_found.extend(found_ids)
        
        if file_ids_found:
            logger.info(f"🔍 DEBUG: Found {len(file_ids_found)} file_id(s) in last message: {file_ids_found}")
            logger.info(f"   Message content preview: {str(content)[:500]}...")
        else:
            logger.warning(f"⚠️ DEBUG: No file_id found in last message content")
            logger.warning(f"   Content type: {type(content)}")
            if isinstance(content, str):
                logger.warning(f"   Content length: {len(content)} chars")
                logger.warning(f"   Content preview: {content[:500]}...")
            elif isinstance(content, list):
                logger.warning(f"   Content items: {len(content)}")
                for i, item in enumerate(content):
                    logger.warning(f"     [{i}] type: {item.get('type')}, preview: {str(item)[:200]}...")

    # ✅ FIX: ALWAYS notify frontend that session is starting (not just when generated)
    # This ensures frontend has time to set up socket listeners before streaming starts
    await send_to_websocket(session_id, {
        'type': 'session_initialized',
        'session_id': session_id,
        'canvas_id': canvas_id,
        'message': 'Session starting' if not session_id_was_generated else 'Session ID was generated by backend'
    })
    logger.info(f"📤 Session initialized event sent: {session_id}")
    
    # ⏰ CRITICAL FIX: Add delay to ensure frontend receives event and sets up listeners
    # This prevents race condition where backend emits Delta/ToolCall events before
    # frontend Chat component has mounted and registered event listeners (especially
    # when navigating from homepage → canvas)
    await asyncio.sleep(0.35)  # 350ms - enough time for navigation + component mount
    logger.debug(f"⏰ Waited 350ms for frontend to set up socket listeners")

    # Create and start langgraph_agent task for chat processing
    print(f'🚀 Starting langgraph_multi_agent for session: {session_id}')
    task = asyncio.create_task(langgraph_multi_agent(
        ai_messages, canvas_id, session_id, text_model, tool_list, system_prompt))
    print(f'🚀 Created task for session: {session_id}')

    # Register the task in stream_tasks (for possible cancellation)
    add_stream_task(session_id, task)
    
    try:
        print(f'🚀 Awaiting task for session: {session_id}')
        # Await completion of the langgraph_agent task
        await task
        print(f'🚀 Task completed for session: {session_id}')
        
        # Log successful chat interaction
        if supabase_logging_service.enabled:
            duration = time.time() - start_time
            response_timestamp = datetime.now(timezone.utc).isoformat()
            
            # Extract user message and system prompt
            user_message = None
            if messages:
                for msg in reversed(messages):
                    if msg.get('role') == 'user':
                        user_message = msg.get('content', '')
                        break
            
            log_data = BotLogData(
                request_timestamp=request_timestamp,
                response_timestamp=response_timestamp,
                user_message=user_message,
                system_prompt=system_prompt,
                response_text="Chat interaction completed successfully",
                input_attachments={
                    "type": "chat",
                    "url": [],
                    "message_count": len(messages),
                    "canvas_id": canvas_id,
                    "text_model": text_model,
                    "tool_count": len(tool_list)
                },
                output_attachments={
                    "type": "response",
                    "content": ["Chat processing completed"]
                },
                chat_history_length=len(messages),
                duration=duration,
                thread_id=session_id,
                additional_metadata={
                    "session_id": session_id,
                    "canvas_id": canvas_id,
                    "interaction_type": "chat",
                    "model_provider": text_model.get('provider'),
                    "model_name": text_model.get('model'),
                    "tools_used": [tool.get('name', 'unknown') for tool in tool_list]
                }
            )
            
            # Log asynchronously
            asyncio.create_task(supabase_logging_service.log_interaction(log_data, user_id))
            
    except asyncio.exceptions.CancelledError:
        logger.warning(f"🛑Session {session_id} cancelled during stream")
        
        # Log cancelled interaction
        if supabase_logging_service.enabled:
            duration = time.time() - start_time
            response_timestamp = datetime.now(timezone.utc).isoformat()
            
            log_data = BotLogData(
                request_timestamp=request_timestamp,
                response_timestamp=response_timestamp,
                user_message=messages[-1].get('content', '') if messages else None,
                system_prompt=system_prompt,
                response_text="Chat interaction cancelled",
                input_attachments={
                    "type": "chat",
                    "url": [],
                    "message_count": len(messages)
                },
                output_attachments={
                    "type": "cancelled",
                    "content": ["Chat processing was cancelled"]
                },
                chat_history_length=len(messages),
                duration=duration,
                thread_id=session_id,
                additional_metadata={
                    "session_id": session_id,
                    "interaction_type": "chat_cancelled",
                    "cancellation_reason": "user_cancelled"
                }
            )
            
            asyncio.create_task(supabase_logging_service.log_interaction(log_data, user_id))
            
    except Exception as e:
        logger.error(f"Error in chat processing: {e}")
        
        # Log error interaction
        if supabase_logging_service.enabled:
            duration = time.time() - start_time
            response_timestamp = datetime.now(timezone.utc).isoformat()
            
            log_data = BotLogData(
                request_timestamp=request_timestamp,
                response_timestamp=response_timestamp,
                user_message=messages[-1].get('content', '') if messages else None,
                system_prompt=system_prompt,
                response_text=f"Error: {str(e)}",
                input_attachments={
                    "type": "chat",
                    "url": [],
                    "message_count": len(messages)
                },
                output_attachments={
                    "type": "error",
                    "content": [f"Chat processing failed: {str(e)}"]
                },
                chat_history_length=len(messages),
                duration=duration,
                thread_id=session_id,
                additional_metadata={
                    "session_id": session_id,
                    "interaction_type": "chat_error",
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            
            asyncio.create_task(supabase_logging_service.log_interaction(log_data, user_id))
            
    finally:
        # Always remove the task from stream_tasks after completion/cancellation
        remove_stream_task(session_id)
        # Notify frontend WebSocket that chat processing is done
        await send_to_websocket(session_id, {
            'type': 'done'
        })

async def handle_ad_generation(data: Dict[str, Any]) -> None:
    """
    Handle an incoming ad generation request.

    Workflow:
    - Parse incoming ad generation data
    - Save campaign and generated content to database
    - Launch ad generation task
    - Manage stream task lifecycle
    - Notify frontend via WebSocket when generation is done

    Args:
        data (dict): Ad generation request data containing:
            - campaign_description: campaign description
            - generation_type: 'headlines', 'ads', or 'big_ideas'
            - session_id: unique session identifier
            - context: optional context data
            - document_analysis: optional document analysis
    """
    # Extract fields from incoming data
    campaign_description: str = data.get('campaign_description', '')
    generation_type: str = data.get('generation_type', 'headlines')
    session_id: str = data.get('session_id', '')
    context: Dict[str, Any] = data.get('context', {})
    document_analysis: Dict[str, Any] = data.get('document_analysis', {})

    if not campaign_description or not session_id:
        await send_to_websocket(session_id, {
            'type': 'error',
            'message': 'Missing required fields: campaign_description and session_id'
        })
        return

    # Create campaign if it doesn't exist
    campaign_id = f"campaign_{session_id}_{int(time.time())}"
    await db_service.create_campaign(
        campaign_id=campaign_id,
        name=f"Campaign {session_id[:8]}",
        description=campaign_description,
        document_analysis=json.dumps(document_analysis) if document_analysis else None
    )

    # Create and start ad generation task
    task = asyncio.create_task(process_ad_generation(
        campaign_id, campaign_description, generation_type, context, document_analysis, session_id))

    # Register the task in stream_tasks (for possible cancellation)
    add_stream_task(session_id, task)
    try:
        # Await completion of the ad generation task
        await task
    except asyncio.exceptions.CancelledError:
        logger.warning(f"🛑 Ad generation session {session_id} cancelled during stream")
    finally:
        # Always remove the task from stream_tasks after completion/cancellation
        remove_stream_task(session_id)
        # Notify frontend WebSocket that ad generation is done
        await send_to_websocket(session_id, {
            'type': 'done'
        })


async def process_ad_generation(campaign_id: str, campaign_description: str, 
                              generation_type: str, context: Dict[str, Any],
                              document_analysis: Dict[str, Any], session_id: str) -> None:
    """
    Process ad generation request using the appropriate service
    """
    try:
        # Import ad generation services
        from services.claude_service import claude_service
        from services.compliance_service import compliance_service
        
        # Generate content based on type
        if generation_type == 'headlines':
            content = await claude_service.generate_headlines(campaign_description, context)
            compliance_results = compliance_service.validate_headlines(content)
        elif generation_type == 'ads':
            headlines = context.get('headlines', [])
            content = await claude_service.generate_social_ads(campaign_description, headlines, context)
            compliance_results = compliance_service.validate_social_ads(content)
        elif generation_type == 'big_ideas':
            content = await claude_service.generate_big_ideas(campaign_description, context)
            compliance_results = compliance_service.validate_big_ideas(content)
        else:
            raise ValueError(f"Unknown generation type: {generation_type}")

        # Save generated content to database
        content_id = f"content_{campaign_id}_{generation_type}_{int(time.time())}"
        await db_service.save_generated_content(
            content_id=content_id,
            campaign_id=campaign_id,
            content_type=generation_type,
            content_data=json.dumps(content),
            compliance_results=json.dumps(compliance_results)
        )

        # Save compliance audit
        audit_id = f"audit_{content_id}"
        avg_score = sum(result.score for result in compliance_results.values()) / len(compliance_results) if compliance_results else 0
        await db_service.save_compliance_audit(
            audit_id=audit_id,
            content_id=content_id,
            content_type=generation_type,
            compliance_score=int(avg_score),
            violations=json.dumps([result.violations for result in compliance_results.values()]),
            suggestions=json.dumps([result.suggestions for result in compliance_results.values()])
        )

        # Send results to frontend
        await send_to_websocket(session_id, {
            'type': 'ad_generation_result',
            'generation_type': generation_type,
            'content': content,
            'compliance_results': compliance_results,
            'campaign_id': campaign_id,
            'content_id': content_id
        })

    except Exception as e:
        logger.error(f"❌ Error in ad generation: {e}")
        await send_to_websocket(session_id, {
            'type': 'error',
            'message': f'Ad generation failed: {str(e)}'
        })

