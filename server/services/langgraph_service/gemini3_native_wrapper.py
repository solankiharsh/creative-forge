"""
LangChain-compatible wrapper for Gemini 3 Pro using native Google GenAI SDK
This bypasses LangChain's wrapper to get proper thought signature support
"""

from typing import Any, Dict, List, Optional, Sequence, cast, AsyncIterator, Iterator
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.callbacks import CallbackManagerForLLMRun, AsyncCallbackManagerForLLMRun
from langchain_core.outputs import ChatGeneration, ChatResult, ChatGenerationChunk
from langchain_core.tools import BaseTool
from pydantic import Field
from utils.logger_config import logger
import asyncio

try:
    from google import genai
    from google.genai import types as genai_types
    GOOGLE_GENAI_AVAILABLE = True
except ImportError:
    GOOGLE_GENAI_AVAILABLE = False
    genai = None
    genai_types = None


class Gemini3NativeChatModel(BaseChatModel):
    """
    LangChain-compatible wrapper for Gemini 3 Pro using native Google GenAI SDK
    This provides proper thought signature support for function calling
    """
    
    model: str = Field(default="gemini-3-pro-preview")
    google_api_key: str = Field(alias="api_key")
    temperature: float = Field(default=1.0)  # Gemini 3 default
    thinking_level: Optional[str] = Field(default="high")  # high, low
    
    class Config:
        arbitrary_types_allowed = True
    
    def __init__(self, **kwargs):
        if not GOOGLE_GENAI_AVAILABLE:
            raise ImportError(
                "google-genai package is required. Install with: poetry add google-genai"
            )
        super().__init__(**kwargs)
        # Store API key - create client per request to avoid thread-safety issues
        self._api_key = self.google_api_key
        # Store bound tools if any
        self._bound_tools = getattr(self, '_bound_tools', None)
    
    
    @property
    def _llm_type(self) -> str:
        return "gemini3-native"
    
    def _generate(
        self,
        messages: Sequence[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Generate a chat response"""
        try:
            # Convert LangChain messages to Google GenAI format
            contents = self._convert_messages(messages)
            
            # Get tools if available (from kwargs or bound tools)
            tools = kwargs.get("tools", None) or (self._bound_tools if hasattr(self, '_bound_tools') and self._bound_tools else None)
            genai_tools = None
            if tools:
                genai_tools = self._convert_tools(tools)
            
            # Build config
            config = genai_types.GenerateContentConfig(
                temperature=self.temperature,
                tools=genai_tools,
            )
            
            # Add thinking_level if supported
            if self.thinking_level:
                # Note: thinking_level may need to be set differently
                # Check SDK documentation for exact parameter name
                pass
            
            # Create client for this request (thread-safe)
            client = genai.Client(api_key=self._api_key)
            
            # Generate response
            response = client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config,
            )
            
            # Convert response back to LangChain format
            return self._convert_response(response, messages)
            
        except Exception as e:
            error_msg = str(e)
            # Check if it's a thought signature error
            if 'thought_signature' in error_msg.lower():
                logger.error("❌ Thought signature error detected")
                logger.error("💡 This happens when function calls from previous turns don't have thought signatures")
                logger.error("💡 The native SDK should preserve these automatically, but LangChain messages may lose them")
                logger.debug(f"Message count: {len(messages)}")
                # Log which messages have tool calls but no original response
                for i, msg in enumerate(messages):
                    if isinstance(msg, AIMessage) and hasattr(msg, 'tool_calls') and msg.tool_calls:
                        has_original = hasattr(msg, 'additional_kwargs') and '_gemini_response' in msg.additional_kwargs
                        logger.debug(f"Message {i}: {len(msg.tool_calls)} tool calls, has original response: {has_original}")
                        if not has_original:
                            logger.warning(f"⚠️  Message {i} with tool_calls missing original response - thought signatures lost")
                            logger.warning(f"   Tool calls: {[tc.get('name') for tc in msg.tool_calls]}")
            logger.error(f"❌ Gemini 3 Native SDK error: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def _extract_text_content(self, content: Any) -> str:
        """Extract text from content which might be a string, list, or dict"""
        if content is None:
            return ""
        
        # If it's already a string, return it
        if isinstance(content, str):
            return content
        
        # If it's a list (OpenAI-style content blocks)
        if isinstance(content, list):
            text_parts = []
            for block in content:
                if isinstance(block, dict):
                    # Handle OpenAI-style content blocks: {'type': 'text', 'text': '...'}
                    if block.get('type') == 'text' and 'text' in block:
                        text_parts.append(str(block['text']))
                    elif 'text' in block:
                        text_parts.append(str(block['text']))
                elif isinstance(block, str):
                    text_parts.append(block)
            return "\n".join(text_parts)
        
        # If it's a dict, try to extract text
        if isinstance(content, dict):
            if 'text' in content:
                return str(content['text'])
            elif 'content' in content:
                return str(content['content'])
        
        # Fallback: convert to string
        return str(content)
    
    def _convert_messages(self, messages: Sequence[BaseMessage]) -> List[genai_types.Content]:
        """Convert LangChain messages to Google GenAI format"""
        contents = []
        
        for msg in messages:
            if isinstance(msg, HumanMessage):
                # Extract text content (handle list/dict formats)
                text_content = self._extract_text_content(msg.content)
                if text_content:
                    parts = [genai_types.Part(text=text_content)]
                    contents.append(genai_types.Content(role="user", parts=parts))
            elif isinstance(msg, AIMessage):
                parts = []
                
                # Check if we have the original Google GenAI response stored
                # This preserves thought signatures automatically
                if hasattr(msg, 'additional_kwargs') and '_gemini_response' in msg.additional_kwargs:
                    # Use the original response's content to preserve thought signatures
                    original_response = msg.additional_kwargs['_gemini_response']
                    if original_response.candidates and original_response.candidates[0].content:
                        # Use the original parts which include thought signatures
                        contents.append(original_response.candidates[0].content)
                        continue
                
                # Otherwise, reconstruct from LangChain format
                # Add text content (handle list/dict formats)
                text_content = self._extract_text_content(msg.content)
                if text_content:
                    part = genai_types.Part(text=text_content)
                    # Try to restore thought signature if stored
                    if hasattr(msg, 'additional_kwargs') and 'thought_signatures' in msg.additional_kwargs:
                        thought_sigs = msg.additional_kwargs['thought_signatures']
                        if 'text_0' in thought_sigs:
                            part.thought_signature = thought_sigs['text_0']
                    parts.append(part)
                
                # Add function calls if present
                if hasattr(msg, 'tool_calls') and msg.tool_calls:
                    for tool_call in msg.tool_calls:
                        tool_call_id = tool_call.get('id', '')
                        func_call = genai_types.FunctionCall(
                            name=tool_call.get('name', ''),
                            args=tool_call.get('args', {}),
                        )
                        part = genai_types.Part(function_call=func_call)
                        # Try to restore thought signature if stored
                        thought_sig_restored = False
                        if hasattr(msg, 'additional_kwargs') and 'thought_signatures' in msg.additional_kwargs:
                            thought_sigs = msg.additional_kwargs['thought_signatures']
                            if tool_call_id in thought_sigs:
                                part.thought_signature = thought_sigs[tool_call_id]
                                thought_sig_restored = True
                        
                        # If thought signature is missing and this is a function call, use workaround
                        # According to Google docs, you can use a dummy string in specific scenarios
                        if not thought_sig_restored:
                            # Workaround: Use dummy thought signature for function calls without one
                            # This is mentioned in Google's docs for specific scenarios where you can't preserve signatures
                            # Reference: https://ai.google.dev/gemini-api/docs/thought-signatures
                            # This is expected when messages come from LangGraph which doesn't preserve thought signatures
                            # The workaround is documented by Google for this scenario
                            logger.debug(f"🔧 Function call {tool_call.get('name')} missing thought signature, using workaround (expected with LangGraph message conversion)")
                            # Use the dummy string as bytes (Google expects bytes for thought signatures)
                            try:
                                part.thought_signature = b"context_engineering_is_the_way_to_go"
                            except Exception as e:
                                # If setting fails, try as string
                                logger.debug(f"Could not set thought_signature as bytes: {e}, trying string")
                                part.thought_signature = "context_engineering_is_the_way_to_go"
                        
                        parts.append(part)
                
                if parts:  # Only add if there are parts
                    contents.append(genai_types.Content(role="model", parts=parts))
            elif isinstance(msg, SystemMessage):
                # System messages are typically prepended to user messages
                # For now, we'll include them as user messages
                text_content = self._extract_text_content(msg.content)
                if text_content:
                    parts = [genai_types.Part(text=text_content)]
                    contents.append(genai_types.Content(role="user", parts=parts))
            elif isinstance(msg, ToolMessage):
                # Tool messages become function responses
                # Google GenAI expects function responses to be dictionaries (JSON objects)
                text_content = self._extract_text_content(msg.content)
                
                # Try to parse as JSON, if it fails, wrap in a dict
                try:
                    import json
                    response_dict = json.loads(text_content) if isinstance(text_content, str) else text_content
                    # Ensure it's a dict
                    if not isinstance(response_dict, dict):
                        response_dict = {"result": response_dict}
                except (json.JSONDecodeError, TypeError):
                    # If not valid JSON, wrap the string in a dict
                    response_dict = {"result": text_content}
                
                func_response = genai_types.FunctionResponse(
                    name=msg.name if hasattr(msg, 'name') else '',
                    response=response_dict,
                )
                parts = [genai_types.Part(function_response=func_response)]
                contents.append(genai_types.Content(role="function", parts=parts))
        
        return contents
    
    def _convert_tools(self, tools: List[BaseTool]) -> List[genai_types.Tool]:
        """Convert LangChain tools to Google GenAI format"""
        function_declarations = []
        
        for tool in tools:
            try:
                # Get tool schema - handle different tool types
                schema = {}
                if hasattr(tool, 'args_schema') and tool.args_schema:
                    try:
                        schema = tool.args_schema.schema()
                    except Exception as e:
                        logger.warning(f"⚠️  Could not get schema from tool {tool.name}: {e}")
                        # Fallback: create empty schema
                        schema = {"type": "object", "properties": {}}
                elif hasattr(tool, 'input_schema'):
                    try:
                        schema = tool.input_schema.schema()
                    except:
                        schema = {"type": "object", "properties": {}}
                else:
                    # No schema available - create minimal schema
                    schema = {"type": "object", "properties": {}}
                
                # Convert to Google GenAI FunctionDeclaration
                func_decl = genai_types.FunctionDeclaration(
                    name=tool.name,
                    description=tool.description or "",
                    parameters=self._convert_schema(schema),
                )
                function_declarations.append(func_decl)
            except Exception as e:
                logger.error(f"❌ Error converting tool {getattr(tool, 'name', 'unknown')}: {e}")
                import traceback
                traceback.print_exc()
                # Skip this tool but continue with others
                continue
        
        if not function_declarations:
            logger.warning("⚠️  No function declarations created from tools")
            return []
        
        return [genai_types.Tool(function_declarations=function_declarations)]
    
    def _convert_schema(self, schema: Dict[str, Any]) -> genai_types.Schema:
        """Convert JSON schema to Google GenAI Schema"""
        # Handle root-level schema (might be object, array, etc.)
        schema_type = schema.get('type', 'object')
        
        if schema_type == 'array':
            # Handle array type - need to define items
            items_schema = schema.get('items', {})
            items_type = items_schema.get('type', 'string') if isinstance(items_schema, dict) else 'string'
            
            return genai_types.Schema(
                type=genai_types.Type.ARRAY,
                items=self._convert_single_property(items_schema) if isinstance(items_schema, dict) else genai_types.Schema(
                    type=self._map_type(items_type),
                ),
            )
        
        # Handle object type
        properties = {}
        required = []
        
        if 'properties' in schema:
            for prop_name, prop_def in schema['properties'].items():
                properties[prop_name] = self._convert_single_property(prop_def)
        
        if 'required' in schema:
            required = schema['required']
        
        return genai_types.Schema(
            type=genai_types.Type.OBJECT,
            properties=properties,
            required=required,
        )
    
    def _convert_single_property(self, prop_def: Dict[str, Any]) -> genai_types.Schema:
        """Convert a single property definition to Google GenAI Schema"""
        prop_type = prop_def.get('type', 'string')
        
        # Handle array properties
        if prop_type == 'array':
            items_schema = prop_def.get('items', {})
            items_type = items_schema.get('type', 'string') if isinstance(items_schema, dict) else 'string'
            
            return genai_types.Schema(
                type=genai_types.Type.ARRAY,
                items=self._convert_single_property(items_schema) if isinstance(items_schema, dict) and items_schema.get('type') == 'object' else genai_types.Schema(
                    type=self._map_type(items_type),
                    description=items_schema.get('description', '') if isinstance(items_schema, dict) else '',
                ),
                description=prop_def.get('description', ''),
            )
        
        # Handle object properties (nested objects)
        if prop_type == 'object':
            nested_properties = {}
            nested_required = []
            
            if 'properties' in prop_def:
                for nested_name, nested_def in prop_def['properties'].items():
                    nested_properties[nested_name] = self._convert_single_property(nested_def)
            
            if 'required' in prop_def:
                nested_required = prop_def['required']
            
            return genai_types.Schema(
                type=genai_types.Type.OBJECT,
                properties=nested_properties,
                required=nested_required,
                description=prop_def.get('description', ''),
            )
        
        # Handle simple types
        return genai_types.Schema(
            type=self._map_type(prop_type),
            description=prop_def.get('description', ''),
            enum=prop_def.get('enum') if 'enum' in prop_def else None,
        )
    
    def _map_type(self, json_type: str) -> genai_types.Type:
        """Map JSON schema type to Google GenAI Type"""
        type_map = {
            'string': genai_types.Type.STRING,
            'integer': genai_types.Type.INTEGER,
            'number': genai_types.Type.NUMBER,
            'boolean': genai_types.Type.BOOLEAN,
            'array': genai_types.Type.ARRAY,
            'object': genai_types.Type.OBJECT,
        }
        return type_map.get(json_type, genai_types.Type.STRING)
    
    def _convert_response(
        self, 
        response: genai_types.GenerateContentResponse,
        original_messages: Sequence[BaseMessage]
    ) -> ChatResult:
        """Convert Google GenAI response to LangChain ChatResult"""
        generations = []
        
        if response.candidates:
            candidate = response.candidates[0]
            if candidate.content and candidate.content.parts:
                # Extract text and function calls
                text_parts = []
                tool_calls = []
                thought_signatures = {}  # Store thought signatures by part index
                
                for idx, part in enumerate(candidate.content.parts):
                    if hasattr(part, 'text') and part.text:
                        text_parts.append(part.text)
                        # Store thought signature if present
                        if hasattr(part, 'thought_signature') and part.thought_signature:
                            thought_signatures[f'text_{idx}'] = part.thought_signature
                    elif hasattr(part, 'function_call') and part.function_call:
                        # Convert function call to LangChain format
                        tool_call_id = f"call_{part.function_call.name}_{hash(str(part.function_call.args))}"
                        tool_calls.append({
                            'name': part.function_call.name,
                            'args': dict(part.function_call.args) if hasattr(part.function_call, 'args') else {},
                            'id': tool_call_id,
                        })
                        # Store thought signature for this function call
                        if hasattr(part, 'thought_signature') and part.thought_signature:
                            thought_signatures[tool_call_id] = part.thought_signature
                
                content = "\n".join(text_parts) if text_parts else ""
                
                # Create AIMessage with thought signatures stored in additional_kwargs
                # Note: tool_calls must be a list (empty list if no tool calls), not None
                message = AIMessage(
                    content=content,
                    tool_calls=tool_calls if tool_calls else [],  # Empty list instead of None
                    additional_kwargs={
                        'thought_signatures': thought_signatures,
                        '_gemini_response': response,  # Store full response for reconstruction
                    } if thought_signatures or response else {
                        '_gemini_response': response,  # Always store response for reconstruction
                    },
                )
                
                generations.append(ChatGeneration(message=message))
        
        return ChatResult(generations=generations)
    
    async def _agenerate(
        self,
        messages: Sequence[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[AsyncCallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Async generate a chat response"""
        # Run the sync method in a thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self._generate(messages, stop, None, **kwargs)
        )
    
    def _stream(
        self,
        messages: Sequence[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> Iterator[ChatGenerationChunk]:
        """Stream chat response"""
        # For now, return a single chunk with the full response
        # Full streaming support can be added later if needed
        try:
            result = self._generate(messages, stop, run_manager, **kwargs)
            # Convert ChatGeneration to ChatGenerationChunk for streaming
            if result.generations:
                for generation in result.generations:
                    # Convert AIMessage to AIMessageChunk
                    message = generation.message
                    chunk_message = AIMessageChunk(
                        content=message.content,
                        tool_calls=message.tool_calls if hasattr(message, 'tool_calls') else None,
                    )
                    yield ChatGenerationChunk(message=chunk_message)
            else:
                # If no generations, yield an empty chunk
                yield ChatGenerationChunk(message=AIMessageChunk(content=""))
        except Exception as e:
            logger.error(f"❌ Error in _stream: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    async def _astream(
        self,
        messages: Sequence[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[AsyncCallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChatGenerationChunk]:
        """Async stream chat response"""
        # For now, return a single chunk with the full response
        # Full streaming support can be added later if needed
        try:
            result = await self._agenerate(messages, stop, run_manager, **kwargs)
            # Convert ChatGeneration to ChatGenerationChunk for streaming
            if result.generations:
                for generation in result.generations:
                    # Convert AIMessage to AIMessageChunk
                    message = generation.message
                    chunk_message = AIMessageChunk(
                        content=message.content,
                        tool_calls=message.tool_calls if hasattr(message, 'tool_calls') else None,
                    )
                    yield ChatGenerationChunk(message=chunk_message)
            else:
                # If no generations, yield an empty chunk
                yield ChatGenerationChunk(message=AIMessageChunk(content=""))
        except Exception as e:
            logger.error(f"❌ Error in _astream: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def bind_tools(
        self,
        tools: Sequence[BaseTool],
        **kwargs: Any,
    ) -> "Gemini3NativeChatModel":
        """Bind tools to the model - returns a new instance with tools bound"""
        try:
            # Create a copy with tools bound
            bound_model = Gemini3NativeChatModel(
                model=self.model,
                api_key=self._api_key,
                temperature=self.temperature,
                thinking_level=self.thinking_level,
            )
            # Store tools for use in _generate
            bound_model._bound_tools = list(tools)
            logger.debug(f"🔧 Bound {len(tools)} tools to Gemini3NativeChatModel")
            return bound_model
        except Exception as e:
            logger.error(f"❌ Error in bind_tools: {e}")
            import traceback
            traceback.print_exc()
            raise

