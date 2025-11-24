# type: ignore[import]
import traceback
from typing import Optional, List, Dict, Any, Callable, Awaitable
from langchain_core.messages import (
    AIMessageChunk,
    ToolCall,
    convert_to_openai_messages,
    ToolMessage,
)
from langgraph.graph import StateGraph
import json
from services.utils.message_utils import strip_base64_for_storage
from utils.logger_config import logger


class StreamProcessor:
    """Stream processor - responsible for handling the streaming output of agents"""

    def __init__(
        self,
        session_id: str,
        canvas_id: str,
        db_service: Any,
        websocket_service: Callable[[str, Dict[str, Any]], Awaitable[None]],
    ):
        self.session_id = session_id
        self.canvas_id = canvas_id
        self.db_service = db_service
        self.websocket_service = websocket_service
        self.tool_calls: List[ToolCall] = []
        self.last_saved_message_index = 0
        self.last_streaming_tool_call_id: Optional[str] = None
        self._session_ensured = False
        self._sent_tool_call_ids: set = set()  # ✅ FIX: Track sent tool call IDs to prevent duplicates

    async def _ensure_session_exists(self, canvas_id: str = None) -> None:
        """Ensure the chat session exists before creating messages"""
        if self._session_ensured:
            return
            
        try:
            # Use the provided canvas_id or fallback to instance canvas_id
            canvas_id = canvas_id or self.canvas_id
            
            # Try to create the session - this will handle both new and existing sessions
            model = "gpt-4o-mini"
            provider = "openai"
            title = "AI Generated Session"
            
            await self.db_service.create_chat_session(
                self.session_id, 
                model, 
                provider, 
                canvas_id, 
                title
            )
            print(f"✅ StreamProcessor ensured session exists: {self.session_id} for canvas: {canvas_id}")
                
            self._session_ensured = True
        except Exception as e:
            print(f"⚠️ StreamProcessor session check failed: {e}")
            # Continue anyway - session might already exist
            self._session_ensured = True

    async def process_stream(
        self, swarm: StateGraph, messages: List[Dict[str, Any]], context: Dict[str, Any]
    ) -> None:
        """Process the entire streaming response

        Args:
            swarm: agent swarm
            messages: message list
            context: context information
        """
        # ✅ FIX: Ensure session exists before any processing
        await self._ensure_session_exists()
        
        self.last_saved_message_index = len(messages) - 1

        compiled_swarm = swarm.compile()

        async for chunk in compiled_swarm.astream(
            {"messages": messages},
            config=context,
            stream_mode=["messages", "custom", 'values'],
        ):
            await self._handle_chunk(chunk)

        # send done event
        await self.websocket_service(self.session_id, {'type': 'done', 'session_id': self.session_id})

    async def _handle_chunk(self, chunk: Any) -> None:
        # print('👇chunk', chunk)
        """Process a single chunk"""
        chunk_type = chunk[0]

        if chunk_type == 'values':
            await self._handle_values_chunk(chunk[1])
        else:
            await self._handle_message_chunk(chunk[1][0])
            
        # 🔍 DEBUG: Check for refusals in agent responses
        try:
            from utils.debug_agent_refusal import detect_refusal_in_response, log_agent_message
            if chunk_type != 'values' and len(chunk) > 1 and len(chunk[1]) > 0:
                message = chunk[1][0]
                if hasattr(message, 'content') and message.content:
                    content = str(message.content)
                    if detect_refusal_in_response(content):
                        print("\n" + "🚫" * 40)
                        print("🚫 AGENT REFUSAL DETECTED IN STREAM!")
                        print("🚫" * 40)
                        print(f"Content: {content[:500]}...")
                        print("🚫" * 40 + "\n")
        except Exception as e:
            pass  # Don't break stream processing if debug fails

    async def _handle_values_chunk(self, chunk_data: Dict[str, Any]) -> None:
        """Process values type chunk"""
        all_messages = chunk_data.get('messages', [])
        oai_messages = convert_to_openai_messages(all_messages)
        # ensure oai_messages is a list type
        if not isinstance(oai_messages, list):
            oai_messages = [oai_messages] if oai_messages else []

        # send all messages to frontend
        await self.websocket_service(
            self.session_id, {'type': 'all_messages', 'messages': oai_messages}
        )

        # ✅ FIX: Save AI response messages to database
        # The main chat handler saves the user's message, but we need to save AI responses
        for i in range(self.last_saved_message_index + 1, len(oai_messages)):
            new_message = oai_messages[i]
            if len(oai_messages) > 0:  # ensure there are messages to save
                # Only save AI messages (not user messages which are already saved)
                if new_message.get('role') == 'assistant':
                    # ✅ FIX: Ensure session exists before creating messages
                    await self._ensure_session_exists()
                    
                    # ✅ FIX: Strip base64 before storing to reduce database size
                    stored_message = strip_base64_for_storage(new_message)
                    await self.db_service.create_message(
                        self.session_id,
                        stored_message.get('role', 'assistant'),
                        json.dumps(stored_message),
                    )
            self.last_saved_message_index = i

    async def _handle_message_chunk(self, ai_message_chunk: AIMessageChunk) -> None:
        """Process message type chunk"""
        # 🔍 DEBUG: Log all message chunks
        try:
            from utils.debug_agent_refusal import detect_refusal_in_response, log_tool_call
            import re
            
            # Check for tool calls
            has_tool_calls = (
                hasattr(ai_message_chunk, 'tool_calls') 
                and ai_message_chunk.tool_calls 
                and len(ai_message_chunk.tool_calls) > 0
            )
            
            if has_tool_calls:
                # Debug: tool call detected (verbose logging disabled)
                # print("\n" + "=" * 80)
                # print("🔧 TOOL CALL DETECTED IN STREAM")
                # print("=" * 80)
                for tc in ai_message_chunk.tool_calls:
                    tool_name = tc.get('name', 'unknown')
                    tool_args = tc.get('args', {})
                    print(f"Tool: {tool_name}")
                    print(f"Args: {json.dumps(tool_args, indent=2)}")
                    log_tool_call(tool_name, tool_args, "Stream chunk")
                print("=" * 80 + "\n")
            
            # Check content for refusals
            content = ai_message_chunk.content
            if content and isinstance(content, str):
                if detect_refusal_in_response(content):
                    print("\n" + "🚫" * 40)
                    print("🚫 REFUSAL IN MESSAGE CHUNK!")
                    print("🚫" * 40)
                    print(f"Full content: {content}")
                    print("🚫" * 40 + "\n")
        except Exception as e:
            print(f"⚠️ Debug error (non-fatal): {e}")
        
        # print('👇ai_message_chunk', ai_message_chunk)
        try:
            content = ai_message_chunk.content

            if isinstance(ai_message_chunk, ToolMessage):
                # tool call result will be sent to frontend in values type, here will appear faster
                oai_message = convert_to_openai_messages([ai_message_chunk])[0]
                print('👇toolcall res oai_message', oai_message)
                await self.websocket_service(
                    self.session_id,
                    {
                        'type': 'tool_call_result',
                        'id': ai_message_chunk.tool_call_id,
                        'message': oai_message,
                    },
                )
            elif content:
                # send text content (delta events for streaming text)
                await self.websocket_service(
                    self.session_id, {
                        'type': 'delta', 
                        'text': content,
                        'session_id': self.session_id,  # Ensure session_id is included
                        'canvas_id': self.canvas_id,  # Include canvas_id for proper routing
                    }
                )
            elif (
                hasattr(ai_message_chunk, 'tool_calls')
                and ai_message_chunk.tool_calls
                and ai_message_chunk.tool_calls[0].get('name')
            ):
                # process tool calls
                await self._handle_tool_calls(ai_message_chunk.tool_calls)

            # process tool call chunks
            if hasattr(ai_message_chunk, 'tool_call_chunks') and len(ai_message_chunk.tool_call_chunks) > 0:
                # Debug: tool_call_chunks detected (verbose logging disabled)
                # print(f'🔧 Has tool_call_chunks attribute: {len(ai_message_chunk.tool_call_chunks)} chunks')
                await self._handle_tool_call_chunks(ai_message_chunk.tool_call_chunks)
            elif hasattr(ai_message_chunk, 'tool_call_chunks'):
                # Only log when there are actually chunks to process
                pass
            else:
                # Debug: no tool_call_chunks (verbose logging disabled)
                # print('🔧 NO tool_call_chunks attribute on ai_message_chunk')
                pass
        except Exception as e:
            # Debug: error in message chunk processing (verbose logging disabled)
            # print('🟠error', e)
            traceback.print_stack()
            
            # Send error message to frontend to clear any stuck states
            await self.websocket_service(
                self.session_id,
                {
                    'type': 'error',
                    'message': f'Processing error: {str(e)[:100]}...',
                    'canvas_id': self.canvas_id,  # Include canvas_id for proper routing
                },
            )

    async def _handle_tool_calls(self, tool_calls: List[ToolCall]) -> None:
        """Process tool calls"""
        self.tool_calls = [tc for tc in tool_calls if tc.get('name')]
        # Debug: tool call event (verbose logging disabled)
        # print('😘tool_call event', tool_calls)
        
        # 🔍 DEBUG: Log tool calls with detailed info
        try:
            from utils.debug_agent_refusal import log_tool_call
            # Debug: handling tool calls (verbose logging disabled)
            # print("\n" + "=" * 80)
            # print("🔧 HANDLING TOOL CALLS")
            # print("=" * 80)
            for tc in tool_calls:
                tool_name = tc.get('name', 'unknown')
                tool_args = tc.get('args', {})
                tool_id = tc.get('id', 'unknown')
                print(f"Tool: {tool_name} (ID: {tool_id})")
                print(f"Args: {json.dumps(tool_args, indent=2)}")
                log_tool_call(tool_name, tool_args, f"Tool call {tool_id}")
            print("=" * 80 + "\n")
        except Exception as e:
            print(f"⚠️ Debug error in _handle_tool_calls (non-fatal): {e}")

        # tools requiring confirmation
        TOOLS_REQUIRING_CONFIRMATION = {
            # 'generate_video_by_kling_v2_jaaz',
            # 'generate_video_by_seedance_v1_lite_i2v',
            # 'generate_video_by_seedance_v1_lite_t2v',
            # 'generate_video_by_seedance_v1_jaaz',
            # 'generate_video_by_hailuo_02_jaaz',
            'generate_video_by_veo3_google',
        }

        for tool_call in self.tool_calls:
            tool_name = tool_call.get('name')
            tool_id = tool_call.get('id')

            # ✅ FIX: Prevent duplicate tool call events
            if tool_id in self._sent_tool_call_ids:
                logger.warning(f"⚠️ Duplicate tool call detected (already sent), skipping: {tool_id} ({tool_name})")
                print(f"⚠️ Duplicate tool call detected (already sent), skipping: {tool_id} ({tool_name})")
                continue

            # check if confirmation is required
            if tool_name in TOOLS_REQUIRING_CONFIRMATION:
                # for tools requiring confirmation, do not send events here, let the tool function handle it
                print(
                    f'🔄 Tool {tool_name} requires confirmation, skipping StreamProcessor event'
                )
                continue
            else:
                # Mark as sent before actually sending (to prevent race conditions)
                self._sent_tool_call_ids.add(tool_id)
                
                await self.websocket_service(
                    self.session_id,
                    {
                        'type': 'tool_call',
                        'id': tool_id,
                        'name': tool_name,
                        'arguments': '{}',
                    },
                )
                
                # Send dynamic planning message for image generation tools
                if 'generate_image' in tool_name.lower():
                    # Map tool names to friendly display names
                    tool_name_mapping = {
                        'generate_image_by_freepik_gemini_2_5_flash': 'Freepik Gemini 2.5 Flash',
                        'generate_image_by_google_gemini_2_5_flash': 'Google Gemini 2.5 Flash',
                        'generate_image_by_freepik_seedream_v4': 'Freepik Seedream v4',
                        'generate_image_by_freepik_imagen3': 'Freepik Imagen 3',
                        'generate_image_by_gpt_image_1_creativeforge': 'GPT Image 1',
                        'generate_image_by_flux_1_1_pro': 'Flux 1.1 Pro',
                        'generate_image_by_imagen_4_creativeforge': 'Imagen 4',
                        'generate_image_by_qwen_image': 'Qwen Image',
                        'generate_image_by_recraft_v3': 'Recraft v3',
                    }
                    
                    display_name = tool_name_mapping.get(tool_name, tool_name.replace('generate_image_by_', '').replace('_', ' ').title())
                    
                    # Send planning message with correct model name (only once per tool call)
                    try:
                        await self.websocket_service(
                            self.session_id,
                            {
                                'type': 'delta',
                                'text': f'Generating your image now with {display_name}...',  # ✅ FIX: Use 'text' not 'content'
                                'session_id': self.session_id,
                                'canvas_id': self.canvas_id,
                            },
                        )
                    except Exception as e:
                        logger.warning(f'⚠️ Failed to send planning message: {e}')
                
                # Create placeholder immediately for image generation tools (before arguments are parsed)
                # No placeholder creation - images will be saved directly to canvas

    async def _handle_tool_call_chunks(self, tool_call_chunks: List[Any]) -> None:
        """Process tool call chunks"""
        # Debug: processing tool call chunks (verbose logging disabled)
        # print(f'🔧 Processing {len(tool_call_chunks)} tool call chunks')
        valid_chunks_sent = False  # Track if we've successfully sent any valid chunks
        for tool_call_chunk in tool_call_chunks:
            # Debug: individual tool call chunk (verbose logging disabled)
            # print(f'🔧 Tool call chunk: {tool_call_chunk}')
            if tool_call_chunk.get('id'):
                # mark the start of a new streaming tool call chunk
                self.last_streaming_tool_call_id = tool_call_chunk.get('id')
                # Debug: set streaming tool call ID (verbose logging disabled)
                # print(f'🔧 Set last_streaming_tool_call_id to: {self.last_streaming_tool_call_id}')
            else:
                if self.last_streaming_tool_call_id:
                    args_text = tool_call_chunk.get('args')
                    
                    # Validate args_text before processing
                    # Handle different types: string, dict, None, empty string
                    if args_text is None:
                        # Debug: args_text is None (verbose logging disabled)
                        # print('🟠 args_text is None, skipping')
                        continue
                    
                    # Convert to string if it's a dict (already parsed JSON)
                    if isinstance(args_text, dict):
                        args_text = json.dumps(args_text)
                        # Debug: converted dict to JSON (verbose logging disabled)
                        # print(f'🔧 Converted dict args to JSON string: {args_text[:100]}...')
                    elif not isinstance(args_text, str):
                        # Convert other types to string
                        args_text = str(args_text)
                        # Debug: converted args to string (verbose logging disabled)
                        # print(f'🔧 Converted args to string: {args_text[:100]}...')
                    
                    # Check if string is empty or just whitespace
                    cleaned_args = args_text.strip() if isinstance(args_text, str) else ""
                    if not cleaned_args:
                        # Debug: empty args_text (verbose logging disabled)
                        # print('🟠 Empty or whitespace-only args_text, skipping')
                        continue
                    
                    # Skip if it's just punctuation or single characters that aren't part of valid JSON
                    # (e.g., ',', '.', ':', etc. that come before actual JSON starts)
                    if len(cleaned_args) <= 2 and cleaned_args in [',', '.', ':', ';', '(', ')', '[', ']', '{', '}']:
                        # Debug: punctuation-only args_text (verbose logging disabled)
                        # print(f'🟠 Skipping punctuation-only args_text: {repr(cleaned_args)}')
                        continue
                    
                    # Skip if it doesn't start with '{' (not a JSON object yet)
                    if not cleaned_args.startswith('{'):
                        # Check if it's just text without JSON structure (like "branding...")
                        if '{' not in cleaned_args:
                            # Debug: non-JSON args_text (verbose logging disabled)
                            # print(f'🟠 Skipping non-JSON args_text (no opening brace): {cleaned_args[:50]}...')
                            continue
                        # If it has '{' but doesn't start with it, try to find the first '{'
                        first_brace = cleaned_args.find('{')
                        if first_brace > 0:
                            cleaned_args = cleaned_args[first_brace:]
                            # Debug: trimmed leading text (verbose logging disabled)
                            # print(f'🔧 Trimmed leading text, starting from first brace: {cleaned_args[:50]}...')
                    
                    # Validate and clean JSON before sending
                    try:
                        # More robust JSON cleaning - find the last valid JSON object
                        # Count braces to find where valid JSON ends
                        brace_count = 0
                        last_valid_index = -1
                        for i, char in enumerate(cleaned_args):
                            if char == '{':
                                brace_count += 1
                            elif char == '}':
                                brace_count -= 1
                                if brace_count == 0:
                                    last_valid_index = i
                                    # Continue to check if there are extra characters
                                elif brace_count < 0:
                                    # Extra closing brace found
                                    break
                        
                        # If we found a valid JSON object, extract it
                        if last_valid_index >= 0:
                            cleaned_args = cleaned_args[:last_valid_index + 1]
                        else:
                            # Fallback: remove trailing semicolons and extra closing braces
                            cleaned_args = cleaned_args.rstrip(';)}').strip()
                            # If still has extra closing brace, remove it
                            open_braces = cleaned_args.count('{')
                            close_braces = cleaned_args.count('}')
                            if close_braces > open_braces:
                                # Remove extra closing braces from the end
                                extra_braces = close_braces - open_braces
                                cleaned_args = cleaned_args.rstrip('}')[:len(cleaned_args) - extra_braces]
                        
                        # Skip if still empty after cleaning
                        if not cleaned_args or cleaned_args.strip() == "":
                            # Debug: args empty after cleaning (verbose logging disabled)
                            # print('🟠 Args empty after cleaning, skipping')
                            continue
                        
                        # Try to parse as JSON to validate
                        parsed_json = json.loads(cleaned_args)
                        
                        # Only send if it's valid JSON and contains actual data
                        if parsed_json and isinstance(parsed_json, dict):
                            # Debug: sending tool call arguments (verbose logging disabled)
                            # print(f'🔧 Sending tool_call_arguments: id={self.last_streaming_tool_call_id}, text={cleaned_args[:100]}...')
                            valid_chunks_sent = True
                            
                            # Placeholder is already created when tool call starts (in _handle_tool_calls)
                            # We could update placeholder dimensions here if aspect_ratio is parsed, but
                            # it's fine to keep the default 1:1 and update when image is generated
                            
                            await self.websocket_service(
                                self.session_id,
                                {
                                    'type': 'tool_call_arguments',
                                    'id': self.last_streaming_tool_call_id,
                                    'text': cleaned_args,
                                },
                            )
                        else:
                            # Debug: invalid JSON structure (verbose logging disabled)
                            # print(f'🟠 Skipping invalid JSON structure: {cleaned_args[:100]}...')
                            pass
                    except json.JSONDecodeError as e:
                        # Only log if it's not an empty string error (which we already handled)
                        # Debug: JSON decode errors are normal during streaming (verbose logging disabled)
                        # if "Expecting value" not in str(e) or cleaned_args:
                        #     print(f'🟠 Invalid JSON in tool call arguments: {e}')
                        #     print(f'🟠 Raw args_text type: {type(args_text)}, value: {str(args_text)[:200]}...')
                        #     print(f'🟠 Cleaned args: {cleaned_args[:200] if cleaned_args else "empty"}...')
                        pass
                        
                        # Try to extract valid JSON from the malformed string
                        if cleaned_args and isinstance(cleaned_args, str):
                            try:
                                # Find the first complete JSON object
                                start_idx = cleaned_args.find('{')
                                if start_idx >= 0:
                                    brace_count = 0
                                    end_idx = start_idx
                                    for i in range(start_idx, len(cleaned_args)):
                                        if cleaned_args[i] == '{':
                                            brace_count += 1
                                        elif cleaned_args[i] == '}':
                                            brace_count -= 1
                                            if brace_count == 0:
                                                end_idx = i
                                                break
                                    
                                    if end_idx > start_idx:
                                        extracted_json = cleaned_args[start_idx:end_idx + 1]
                                        parsed_json = json.loads(extracted_json)
                                        # Debug: extracted valid JSON (verbose logging disabled)
                                        # print(f'🔧 Extracted valid JSON: {extracted_json[:100]}...')
                                        valid_chunks_sent = True
                                        await self.websocket_service(
                                            self.session_id,
                                            {
                                                'type': 'tool_call_arguments',
                                                'id': self.last_streaming_tool_call_id,
                                                'text': extracted_json,
                                            },
                                        )
                            except Exception as extract_error:
                                # Debug: failed to extract JSON (verbose logging disabled - normal during streaming)
                                # print(f'🟠 Failed to extract JSON: {extract_error}')
                                # Don't send error for normal streaming JSON parsing issues
                                # The frontend timeout will handle stuck states
                                pass
                    except Exception as e:
                        # Debug: unexpected errors (verbose logging disabled - only log critical errors)
                        # print(f'🟠 Unexpected error processing tool call args: {e}')
                        # print(f'🟠 Args type: {type(args_text)}, value: {str(args_text)[:200] if args_text else "None"}...')
                        # Only send error for truly unexpected errors (not JSON parsing during streaming)
                        # The frontend timeout will handle most stuck states
                        pass
                else:
                    # Debug: no streaming tool call ID (verbose logging disabled)
                    # print('🟠no last_streaming_tool_call_id', tool_call_chunk)
        
        # If we processed chunks but never sent any valid ones, and we have a tool call ID,
        # it means the tool call completely failed. However, we don't send an error here
        # because the stream might still complete with a 'done' event, which will clear the pending state.
        # The frontend timeout (60 seconds) will handle truly stuck cases.
                    pass
