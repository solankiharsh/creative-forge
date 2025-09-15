# services/chat_service.py

# Import necessary modules
import asyncio
import time
import json
from typing import Dict, Any, List, Optional

# Import service modules
from models.tool_model import ToolInfoJson
from services.db_service import db_service
from services.langgraph_service import langgraph_multi_agent
from services.websocket_service import send_to_websocket
from services.stream_service import add_stream_task, remove_stream_task
from models.config_model import ModelInfo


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
    session_id: str = data.get('session_id', '')
    canvas_id: str = data.get('canvas_id', '')
    text_model: ModelInfo = data.get('text_model', {})
    tool_list: List[ToolInfoJson] = data.get('tool_list', [])

    print('👇 chat_service got tool_list', tool_list)

    # TODO: save and fetch system prompt from db or settings config
    system_prompt: Optional[str] = data.get('system_prompt')

    # If there is only one message, create a new chat session
    if len(messages) == 1:
        # create new session
        prompt = messages[0].get('content', '')
        # TODO: Better way to determin when to create new chat session.
        await db_service.create_chat_session(session_id, text_model.get('model'), text_model.get('provider'), canvas_id, (prompt[:200] if isinstance(prompt, str) else ''))

    await db_service.create_message(session_id, messages[-1].get('role', 'user'), json.dumps(messages[-1])) if len(messages) > 0 else None

    # Create and start langgraph_agent task for chat processing
    task = asyncio.create_task(langgraph_multi_agent(
        messages, canvas_id, session_id, text_model, tool_list, system_prompt))

    # Register the task in stream_tasks (for possible cancellation)
    add_stream_task(session_id, task)
    try:
        # Await completion of the langgraph_agent task
        await task
    except asyncio.exceptions.CancelledError:
        print(f"🛑Session {session_id} cancelled during stream")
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
        print(f"🛑 Ad generation session {session_id} cancelled during stream")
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
        print(f"❌ Error in ad generation: {e}")
        await send_to_websocket(session_id, {
            'type': 'error',
            'message': f'Ad generation failed: {str(e)}'
        })

