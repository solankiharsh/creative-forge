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
                print("\n" + "=" * 80)
                print("🔧 TOOL CALL DETECTED IN STREAM")
                print("=" * 80)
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
                # send text content
                await self.websocket_service(
                    self.session_id, {'type': 'delta', 'text': content}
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
                print(f'🔧 Has tool_call_chunks attribute: {len(ai_message_chunk.tool_call_chunks)} chunks')
                await self._handle_tool_call_chunks(ai_message_chunk.tool_call_chunks)
            elif hasattr(ai_message_chunk, 'tool_call_chunks'):
                # Only log when there are actually chunks to process
                pass
            else:
                print('🔧 NO tool_call_chunks attribute on ai_message_chunk')
        except Exception as e:
            print('🟠error', e)
            traceback.print_stack()
            
            # Send error message to frontend to clear any stuck states
            await self.websocket_service(
                self.session_id,
                {
                    'type': 'error',
                    'message': f'Processing error: {str(e)[:100]}...',
                },
            )

    async def _handle_tool_calls(self, tool_calls: List[ToolCall]) -> None:
        """Process tool calls"""
        self.tool_calls = [tc for tc in tool_calls if tc.get('name')]
        print('😘tool_call event', tool_calls)
        
        # 🔍 DEBUG: Log tool calls with detailed info
        try:
            from utils.debug_agent_refusal import log_tool_call
            print("\n" + "=" * 80)
            print("🔧 HANDLING TOOL CALLS")
            print("=" * 80)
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

            # check if confirmation is required
            if tool_name in TOOLS_REQUIRING_CONFIRMATION:
                # for tools requiring confirmation, do not send events here, let the tool function handle it
                print(
                    f'🔄 Tool {tool_name} requires confirmation, skipping StreamProcessor event'
                )
                continue
            else:
                await self.websocket_service(
                    self.session_id,
                    {
                        'type': 'tool_call',
                        'id': tool_call.get('id'),
                        'name': tool_name,
                        'arguments': '{}',
                    },
                )

    async def _handle_tool_call_chunks(self, tool_call_chunks: List[Any]) -> None:
        """Process tool call chunks"""
        print(f'🔧 Processing {len(tool_call_chunks)} tool call chunks')
        for tool_call_chunk in tool_call_chunks:
            print(f'🔧 Tool call chunk: {tool_call_chunk}')
            if tool_call_chunk.get('id'):
                # mark the start of a new streaming tool call chunk
                self.last_streaming_tool_call_id = tool_call_chunk.get('id')
                print(f'🔧 Set last_streaming_tool_call_id to: {self.last_streaming_tool_call_id}')
            else:
                if self.last_streaming_tool_call_id:
                    args_text = tool_call_chunk.get('args')
                    
                    # Validate and clean JSON before sending
                    if args_text:
                        try:
                            # Clean the JSON by removing common malformed endings
                            cleaned_args = args_text.strip()
                            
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
                            
                            # Try to parse as JSON to validate
                            parsed_json = json.loads(cleaned_args)
                            
                            # Only send if it's valid JSON and contains actual data
                            if parsed_json and isinstance(parsed_json, dict):
                                print(f'🔧 Sending tool_call_arguments: id={self.last_streaming_tool_call_id}, text={cleaned_args}')
                                
                                await self.websocket_service(
                                    self.session_id,
                                    {
                                        'type': 'tool_call_arguments',
                                        'id': self.last_streaming_tool_call_id,
                                        'text': cleaned_args,
                                    },
                                )
                            else:
                                print(f'🟠 Skipping invalid JSON structure: {cleaned_args[:100]}...')
                        except json.JSONDecodeError as e:
                            print(f'🟠 Invalid JSON in tool call arguments: {e}')
                            print(f'🟠 Raw args_text: {args_text[:200]}...')
                            print(f'🟠 Cleaned args: {cleaned_args[:200] if "cleaned_args" in locals() else "N/A"}...')
                            # Try to extract valid JSON from the malformed string
                            try:
                                # Find the first complete JSON object
                                start_idx = args_text.find('{')
                                if start_idx >= 0:
                                    brace_count = 0
                                    end_idx = start_idx
                                    for i in range(start_idx, len(args_text)):
                                        if args_text[i] == '{':
                                            brace_count += 1
                                        elif args_text[i] == '}':
                                            brace_count -= 1
                                            if brace_count == 0:
                                                end_idx = i
                                                break
                                    
                                    if end_idx > start_idx:
                                        extracted_json = args_text[start_idx:end_idx + 1]
                                        parsed_json = json.loads(extracted_json)
                                        print(f'🔧 Extracted valid JSON: {extracted_json[:100]}...')
                                        await self.websocket_service(
                                            self.session_id,
                                            {
                                                'type': 'tool_call_arguments',
                                                'id': self.last_streaming_tool_call_id,
                                                'text': extracted_json,
                                            },
                                        )
                            except Exception as extract_error:
                                print(f'🟠 Failed to extract JSON: {extract_error}')
                                # Don't send anything to frontend if JSON is invalid
                    else:
                        print('🟠 Empty args_text in tool call chunk')
                else:
                    print('🟠no last_streaming_tool_call_id', tool_call_chunk)
                    
