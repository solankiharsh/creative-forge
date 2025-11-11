from models.tool_model import ToolInfoJson
from services.db_service import db_service
from .StreamProcessor import StreamProcessor
from .agent_manager import AgentManager
import traceback
from utils.http_client import HttpClient
from langgraph_swarm import create_swarm  # type: ignore
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from services.websocket_service import send_to_websocket  # type: ignore
from services.config_service import config_service
from typing import Optional, List, Dict, Any, cast, Set, TypedDict
from models.config_model import ModelInfo
from utils.logger_config import logger


class ContextInfo(TypedDict):
    """Context information passed to tools"""

    canvas_id: str
    session_id: str
    model_info: Dict[str, List[ModelInfo]]


def _fix_chat_history(messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Fix incomplete tool calls in chat history

    According to LangGraph documentation, remove tool_calls that do not have a corresponding ToolMessage
    Reference: https://langchain-ai.github.io/langgraph/troubleshooting/errors/INVALID_CHAT_HISTORY/
    """
    if not messages:
        return messages

    fixed_messages: List[Dict[str, Any]] = []
    tool_call_ids: Set[str] = set()

    # first pass: collect all tool_call_ids from ToolMessage
    for msg in messages:
        if msg.get('role') == 'tool' and msg.get('tool_call_id'):
            tool_call_id = msg.get('tool_call_id')
            if tool_call_id:
                tool_call_ids.add(tool_call_id)

    # second pass: fix tool_calls in AIMessage
    for msg in messages:
        if msg.get('role') == 'assistant' and msg.get('tool_calls'):
            # filter out tool_calls that do not have a corresponding ToolMessage
            valid_tool_calls: List[Dict[str, Any]] = []
            removed_calls: List[str] = []

            for tool_call in msg.get('tool_calls', []):
                tool_call_id = tool_call.get('id')
                if tool_call_id in tool_call_ids:
                    valid_tool_calls.append(tool_call)
                elif tool_call_id:
                    removed_calls.append(tool_call_id)

            # record repair information
            if removed_calls:
                print(
                    f"🔧 fixed chat history: removed {len(removed_calls)} incomplete tool calls: {removed_calls}"
                )

            # update messages
            if valid_tool_calls:
                msg_copy = msg.copy()
                msg_copy['tool_calls'] = valid_tool_calls
                fixed_messages.append(msg_copy)
            elif msg.get(
                'content'
            ):  # if there are no valid tool_calls but content, keep the message
                msg_copy = msg.copy()
                msg_copy.pop('tool_calls', None)  # remove empty tool_calls
                fixed_messages.append(msg_copy)
            # if there are no valid tool_calls and no content, skip this message
        else:
            # non-assistant messages or messages without tool_calls are kept as is
            fixed_messages.append(msg)

    return fixed_messages


async def langgraph_multi_agent(
    messages: List[Dict[str, Any]],
    canvas_id: str,
    session_id: str,
    text_model: ModelInfo,
    tool_list: List[ToolInfoJson],
    system_prompt: Optional[str] = None,
) -> None:
    """Multi-agent processing function

    Args:
        messages: message history
        canvas_id: canvas ID
        session_id: session ID
        text_model: text model configuration
        tool_list: tool list
        system_prompt: system_prompt
    """
    try:
        # 🔍 DEBUG: Import debug utilities
        from utils.debug_agent_refusal import (
            log_agent_message, 
            log_tool_call, 
            detect_refusal_in_response,
            log_system_prompt_check
        )
        import re
        
        print('🚀 langgraph_multi_agent called')
        print(f'🚀 messages: {len(messages)}')
        print(f'🚀 text_model: {text_model}')
        print(f'🚀 tool_list: {len(tool_list)}')
        print(f'🚀 session_id: {session_id}')
        print(f'🚀 canvas_id: {canvas_id}')
        
        # 🔍 DEBUG: Log system prompt
        if system_prompt:
            log_system_prompt_check(system_prompt)
        
        # 🔍 DEBUG: Log all messages, especially looking for file_id
        print("\n" + "=" * 80)
        print("🔍 DEBUG: ANALYZING MESSAGES FOR FILE_ID")
        print("=" * 80)
        for i, msg in enumerate(messages):
            role = msg.get('role', 'unknown')
            content = msg.get('content', '')
            print(f"\nMessage {i+1} (role: {role}):")
            if isinstance(content, str):
                # Check for file_id
                file_id_pattern = r'file_id=["\']([^"\']+)["\']'
                file_ids = re.findall(file_id_pattern, content)
                if file_ids:
                    print(f"  ✅ FOUND file_ids: {file_ids}")
                    print(f"  Content snippet: {content[:200]}...")
                else:
                    print(f"  ⚠️ No file_id found")
                    print(f"  Content preview: {content[:100]}...")
            log_agent_message(msg, f"Message {i+1}")
        print("=" * 80 + "\n")
        
        # 0. fix message history
        fixed_messages = _fix_chat_history(messages)

        # 2. text model - use the model selected from UI
        logger.info(f"📌 Using text model from UI selection: provider={text_model.get('provider')}, model={text_model.get('model')}")
        try:
            text_model_instance = _create_text_model(text_model)
        except Exception as e:
            error_msg = str(e)
            # Handle authentication errors gracefully - fallback to OpenAI
            if '401' in error_msg or 'authentication_error' in error_msg.lower() or 'invalid x-api-key' in error_msg.lower():
                logger.warning(f"⚠️  Model creation failed due to authentication error, falling back to OpenAI gpt-4o-mini")
                logger.warning(f"⚠️  Original error: {error_msg[:200]}")
                text_model_instance = _create_text_model({'provider': 'openai', 'model': 'gpt-4o-mini'})
            else:
                # Re-raise other errors
                raise

        # 3. create agents
        print(f'👇Creating agents with {len(tool_list)} tools')
        agents = AgentManager.create_agents(
            text_model_instance,
            tool_list,  # pass in all registered tools
            system_prompt or "",
        )
        agent_names = [agent.name for agent in agents]
        print('👇agent_names', agent_names)
        print(f'👇Created {len(agents)} agents')
        last_agent = AgentManager.get_last_active_agent(fixed_messages, agent_names)

        print('👇last_agent', last_agent)

        # 4. create agent swarm
        swarm = create_swarm(
            agents=agents,  # type: ignore
            default_active_agent=last_agent if last_agent else agent_names[0],
        )

        # 5. create context
        context = {
            'canvas_id': canvas_id,
            'session_id': session_id,
            'tool_list': tool_list,
        }

        # 6. stream processing
        processor = StreamProcessor(
            session_id, canvas_id, db_service, send_to_websocket
        )  # type: ignore
        print(f'👇Starting stream processing for session: {session_id}')
        await processor.process_stream(swarm, fixed_messages, context)
        print(f'👇Stream processing completed for session: {session_id}')

    except Exception as e:
        await _handle_error(e, session_id)


def _create_text_model(text_model: ModelInfo) -> Any:
    """Create language model instance"""
    model = text_model.get('model') or 'gpt-4o-mini'  # ✅ FIX: Provide default model
    provider = text_model.get('provider') or 'openai'  # ✅ FIX: Provide default provider
    url = text_model.get('url')
    # Get API key from config_service (which loads from env vars at initialization)
    api_key = config_service.app_config.get(provider, {}).get(  # type: ignore
        "api_key", ""
    )

    # TODO: Verify if max token is working
    # max_tokens = text_model.get('max_tokens', 8148)

    if provider == 'ollama':
        logger.info(f"🤖 Creating Ollama model: {model} with base_url: {url}")
        return ChatOllama(
            model=model,
            base_url=url,
        )
    elif provider == 'anthropic':
        # Use ChatAnthropic for Anthropic models
        # Ensure API key is available (from config_service which loads from env)
        from langchain_anthropic import ChatAnthropic
        import os
        # Ensure ANTHROPIC_API_KEY env var is set (ChatAnthropic may read from env)
        if api_key and not os.getenv('ANTHROPIC_API_KEY'):
            os.environ['ANTHROPIC_API_KEY'] = api_key
        if not api_key:
            logger.warning("⚠️  ANTHROPIC_API_KEY not found in config (should be loaded from env)")
            # Fallback to OpenAI if no Anthropic key
            logger.warning("⚠️  Falling back to OpenAI gpt-4o-mini due to missing Anthropic API key")
            return _create_text_model({'provider': 'openai', 'model': 'gpt-4o-mini'})
        
        try:
            logger.info(f"🤖 Creating Anthropic model: {model} with api_key: {api_key[:10] if api_key else 'None'}...")
            chat_model = ChatAnthropic(
                model=model,
                anthropic_api_key=api_key if api_key else None,  # type: ignore - correct parameter name
                default_request_timeout=300,
                anthropic_api_url=url if url else None,
                temperature=0,
            )
            return chat_model
        except Exception as e:
            error_msg = str(e)
            # Handle 401 authentication errors gracefully
            if '401' in error_msg or 'authentication_error' in error_msg.lower() or 'invalid x-api-key' in error_msg.lower():
                logger.warning(f"⚠️  Anthropic API key authentication failed (401): {error_msg}")
                logger.warning("⚠️  Anthropic models are optional - falling back to OpenAI gpt-4o-mini")
                # Fallback to OpenAI if Anthropic auth fails
                return _create_text_model({'provider': 'openai', 'model': 'gpt-4o-mini'})
            else:
                # Re-raise other errors
                raise
    elif provider == 'google':
        # Use ChatGoogleGenerativeAI for Google Gemini models
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            logger.info(f"🤖 Creating Google Gemini model: {model} with api_key: {api_key[:10] if api_key else 'None'}...")
            return ChatGoogleGenerativeAI(
                model=model,
                google_api_key=api_key,  # type: ignore
                temperature=0,
            )
        except ImportError:
            logger.error("❌ langchain-google-genai not installed. Install with: poetry add langchain-google-genai")
            raise ImportError("langchain-google-genai package is required for Google provider. Install with: poetry add langchain-google-genai")
    else:
        # Create httpx client with SSL configuration for ChatOpenAI
        # This handles OpenAI and other OpenAI-compatible providers
        http_client = HttpClient.create_sync_client()
        http_async_client = HttpClient.create_async_client()
        
        # GPT-5 models require temperature=1 (default), not 0
        # Check if model name starts with 'gpt-5' (excluding gpt-5-chat-latest which works with 0)
        temperature = 1 if model.startswith('gpt-5') and not model.startswith('gpt-5-chat-latest') else 0
        
        logger.info(f"🤖 Creating OpenAI-compatible model: {model} (provider: {provider}) with base_url: {url}, temperature: {temperature}")
        return ChatOpenAI(
            model=model,
            api_key=api_key,  # type: ignore
            timeout=300,
            base_url=url,
            temperature=temperature,
            # max_tokens=max_tokens, # TODO: disabled for now
            http_client=http_client,
            http_async_client=http_async_client,
        )


async def _handle_error(error: Exception, session_id: str) -> None:
    """Handle error with detailed logging"""
    error_msg = str(error)
    error_type = type(error).__name__
    
    # Check for authentication errors (401) - these are optional and shouldn't break the canvas
    is_auth_error = (
        "401" in error_msg or 
        "authentication_error" in error_msg.lower() or 
        "invalid x-api-key" in error_msg.lower() or
        "AuthenticationError" in error_type
    )
    
    if is_auth_error:
        logger.warning(f"⚠️  Authentication error (401) in langgraph_agent (session: {session_id}): {error_type}")
        logger.warning(f"⚠️  This is an optional provider - canvas will continue to function")
        logger.warning(f"⚠️  Error details: {error_msg[:200]}...")
        # Don't send auth errors to frontend as they're optional
        # Just log and continue
        return
    
    # Log detailed error information for other errors
    logger.error(f"❌ Error in langgraph_agent (session: {session_id}): {error_type}: {error_msg}")
    
    # Check for specific error types
    if "404" in error_msg or "NotFoundError" in error_type:
        logger.error(f"💥 API 404 Error - This usually means:")
        logger.error(f"   1. The model name is incorrect or doesn't exist")
        logger.error(f"   2. The API endpoint URL is wrong")
        logger.error(f"   3. The API key doesn't have access to this model")
        logger.error(f"   4. Using wrong provider client (e.g., OpenAI client for Anthropic model)")
    
    # Log full traceback for debugging
    tb_str = traceback.format_exc()
    logger.debug(f"Full traceback:\n{tb_str}")
    traceback.print_exc()

    await send_to_websocket(
        session_id, cast(Dict[str, Any], {'type': 'error', 'error': error_msg})
    )
