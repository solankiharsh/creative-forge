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

        # 2. text model
        text_model_instance = _create_text_model(text_model)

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
    api_key = config_service.app_config.get(provider, {}).get(  # type: ignore
        "api_key", ""
    )

    # TODO: Verify if max token is working
    # max_tokens = text_model.get('max_tokens', 8148)

    if provider == 'ollama':
        return ChatOllama(
            model=model,
            base_url=url,
        )
    else:
        # Create httpx client with SSL configuration for ChatOpenAI
        http_client = HttpClient.create_sync_client()
        http_async_client = HttpClient.create_async_client()
        return ChatOpenAI(
            model=model,
            api_key=api_key,  # type: ignore
            timeout=300,
            base_url=url,
            temperature=0,
            # max_tokens=max_tokens, # TODO: 暂时注释掉有问题的参数
            http_client=http_client,
            http_async_client=http_async_client,
        )


async def _handle_error(error: Exception, session_id: str) -> None:
    """Handle error"""
    print('Error in langgraph_agent', error)
    tb_str = traceback.format_exc()
    print(f"Full traceback:\n{tb_str}")
    traceback.print_exc()

    await send_to_websocket(
        session_id, cast(Dict[str, Any], {'type': 'error', 'error': str(error)})
    )
