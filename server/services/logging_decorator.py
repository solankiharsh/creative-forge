"""
Logging Decorator for AI Tool Functions
Automatically captures and logs AI interactions to Supabase
"""

import time
import asyncio
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Callable, Union
from functools import wraps
from loguru import logger

from .supabase_logging_service import supabase_logging_service, BotLogData


def log_ai_interaction(
    tool_name: str,
    capture_input: bool = True,
    capture_output: bool = True,
    capture_duration: bool = True,
    capture_cost: bool = False,
    additional_metadata: Optional[Dict[str, Any]] = None
):
    """
    Decorator to automatically log AI tool interactions to Supabase
    
    Args:
        tool_name: Name of the tool for logging purposes
        capture_input: Whether to capture input parameters
        capture_output: Whether to capture output results
        capture_duration: Whether to measure and log execution duration
        capture_cost: Whether to calculate and log cost (requires cost calculation logic)
        additional_metadata: Additional metadata to include in logs
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            if not supabase_logging_service.enabled:
                return await func(*args, **kwargs)
            
            request_timestamp = datetime.now(timezone.utc).isoformat()
            start_time = time.time()
            
            # Extract user message and system prompt from kwargs if available
            user_message = kwargs.get('user_message') or kwargs.get('prompt') or kwargs.get('query')
            system_prompt = kwargs.get('system_prompt')
            thread_id = kwargs.get('thread_id') or kwargs.get('session_id')
            user_id = kwargs.get('user_id')
            
            # Prepare input attachments if capturing input
            input_attachments = None
            if capture_input:
                input_attachments = {
                    "type": "text",
                    "url": [],
                    "parameters": {k: v for k, v in kwargs.items() if k not in ['user_message', 'prompt', 'query', 'system_prompt', 'thread_id', 'session_id', 'user_id']}
                }
            
            try:
                # Execute the function
                result = await func(*args, **kwargs)
                
                # Calculate duration
                duration = time.time() - start_time if capture_duration else None
                response_timestamp = datetime.now(timezone.utc).isoformat()
                
                # Prepare output attachments if capturing output
                output_attachments = None
                if capture_output and result:
                    if isinstance(result, dict):
                        output_attachments = {
                            "type": "structured",
                            "content": [str(result)]
                        }
                    else:
                        output_attachments = {
                            "type": "text",
                            "content": [str(result)]
                        }
                
                # Calculate cost if requested (placeholder - implement based on your cost calculation logic)
                cost = None
                if capture_cost:
                    # TODO: Implement cost calculation based on tokens used, model, etc.
                    cost = 0.0
                
                # Prepare additional metadata
                metadata = additional_metadata or {}
                metadata.update({
                    "tool_name": tool_name,
                    "function_name": func.__name__
                })
                
                # Create log data
                log_data = BotLogData(
                    request_timestamp=request_timestamp,
                    response_timestamp=response_timestamp,
                    user_message=user_message,
                    system_prompt=system_prompt,
                    response_text=str(result) if capture_output else None,
                    input_attachments=input_attachments,
                    output_attachments=output_attachments,
                    chat_history_length=kwargs.get('chat_history_length'),
                    duration=duration,
                    cost=cost,
                    thread_id=thread_id,
                    additional_metadata=metadata
                )
                
                # Log asynchronously (don't wait for completion)
                asyncio.create_task(supabase_logging_service.log_interaction(log_data, user_id))
                
                return result
                
            except Exception as e:
                # Log error case
                duration = time.time() - start_time if capture_duration else None
                response_timestamp = datetime.now(timezone.utc).isoformat()
                
                error_metadata = additional_metadata or {}
                error_metadata.update({
                    "tool_name": tool_name,
                    "function_name": func.__name__,
                    "error": str(e),
                    "error_type": type(e).__name__
                })
                
                log_data = BotLogData(
                    request_timestamp=request_timestamp,
                    response_timestamp=response_timestamp,
                    user_message=user_message,
                    system_prompt=system_prompt,
                    response_text=f"Error: {str(e)}",
                    input_attachments=input_attachments,
                    output_attachments={"type": "error", "content": [str(e)]},
                    chat_history_length=kwargs.get('chat_history_length'),
                    duration=duration,
                    cost=0.0,
                    thread_id=thread_id,
                    additional_metadata=error_metadata
                )
                
                # Log error asynchronously
                asyncio.create_task(supabase_logging_service.log_interaction(log_data, user_id))
                
                # Re-raise the exception
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            if not supabase_logging_service.enabled:
                return func(*args, **kwargs)
            
            request_timestamp = datetime.now(timezone.utc).isoformat()
            start_time = time.time()
            
            # Extract user message and system prompt from kwargs if available
            user_message = kwargs.get('user_message') or kwargs.get('prompt') or kwargs.get('query')
            system_prompt = kwargs.get('system_prompt')
            thread_id = kwargs.get('thread_id') or kwargs.get('session_id')
            user_id = kwargs.get('user_id')
            
            # Prepare input attachments if capturing input
            input_attachments = None
            if capture_input:
                input_attachments = {
                    "type": "text",
                    "url": [],
                    "parameters": {k: v for k, v in kwargs.items() if k not in ['user_message', 'prompt', 'query', 'system_prompt', 'thread_id', 'session_id', 'user_id']}
                }
            
            try:
                # Execute the function
                result = func(*args, **kwargs)
                
                # Calculate duration
                duration = time.time() - start_time if capture_duration else None
                response_timestamp = datetime.now(timezone.utc).isoformat()
                
                # Prepare output attachments if capturing output
                output_attachments = None
                if capture_output and result:
                    if isinstance(result, dict):
                        output_attachments = {
                            "type": "structured",
                            "content": [str(result)]
                        }
                    else:
                        output_attachments = {
                            "type": "text",
                            "content": [str(result)]
                        }
                
                # Calculate cost if requested
                cost = None
                if capture_cost:
                    # TODO: Implement cost calculation
                    cost = 0.0
                
                # Prepare additional metadata
                metadata = additional_metadata or {}
                metadata.update({
                    "tool_name": tool_name,
                    "function_name": func.__name__
                })
                
                # Create log data
                log_data = BotLogData(
                    request_timestamp=request_timestamp,
                    response_timestamp=response_timestamp,
                    user_message=user_message,
                    system_prompt=system_prompt,
                    response_text=str(result) if capture_output else None,
                    input_attachments=input_attachments,
                    output_attachments=output_attachments,
                    chat_history_length=kwargs.get('chat_history_length'),
                    duration=duration,
                    cost=cost,
                    thread_id=thread_id,
                    additional_metadata=metadata
                )
                
                # Log asynchronously (don't wait for completion)
                asyncio.create_task(supabase_logging_service.log_interaction(log_data, user_id))
                
                return result
                
            except Exception as e:
                # Log error case
                duration = time.time() - start_time if capture_duration else None
                response_timestamp = datetime.now(timezone.utc).isoformat()
                
                error_metadata = additional_metadata or {}
                error_metadata.update({
                    "tool_name": tool_name,
                    "function_name": func.__name__,
                    "error": str(e),
                    "error_type": type(e).__name__
                })
                
                log_data = BotLogData(
                    request_timestamp=request_timestamp,
                    response_timestamp=response_timestamp,
                    user_message=user_message,
                    system_prompt=system_prompt,
                    response_text=f"Error: {str(e)}",
                    input_attachments=input_attachments,
                    output_attachments={"type": "error", "content": [str(e)]},
                    chat_history_length=kwargs.get('chat_history_length'),
                    duration=duration,
                    cost=0.0,
                    thread_id=thread_id,
                    additional_metadata=error_metadata
                )
                
                # Log error asynchronously
                asyncio.create_task(supabase_logging_service.log_interaction(log_data, user_id))
                
                # Re-raise the exception
                raise
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def log_chat_interaction(
    session_id: str,
    user_id: Optional[str] = None,
    thread_id: Optional[str] = None
):
    """
    Decorator specifically for chat interactions
    
    Args:
        session_id: Chat session identifier
        user_id: User identifier
        thread_id: Thread identifier (optional)
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if not supabase_logging_service.enabled:
                return await func(*args, **kwargs)
            
            request_timestamp = datetime.now(timezone.utc).isoformat()
            start_time = time.time()
            
            try:
                result = await func(*args, **kwargs)
                
                duration = time.time() - start_time
                response_timestamp = datetime.now(timezone.utc).isoformat()
                
                # Extract messages from args/kwargs
                messages = kwargs.get('messages', [])
                user_message = None
                system_prompt = None
                
                if messages:
                    # Get the last user message
                    for msg in reversed(messages):
                        if msg.get('role') == 'user':
                            user_message = msg.get('content', '')
                            break
                    
                    # Get system prompt if available
                    for msg in messages:
                        if msg.get('role') == 'system':
                            system_prompt = msg.get('content', '')
                            break
                
                # Create log data
                log_data = BotLogData(
                    request_timestamp=request_timestamp,
                    response_timestamp=response_timestamp,
                    user_message=user_message,
                    system_prompt=system_prompt,
                    response_text=str(result) if result else None,
                    input_attachments={
                        "type": "chat",
                        "url": [],
                        "message_count": len(messages)
                    },
                    output_attachments={
                        "type": "response",
                        "content": [str(result)] if result else []
                    },
                    chat_history_length=len(messages),
                    duration=duration,
                    thread_id=thread_id or session_id,
                    additional_metadata={
                        "session_id": session_id,
                        "interaction_type": "chat"
                    }
                )
                
                # Log asynchronously
                asyncio.create_task(supabase_logging_service.log_interaction(log_data, user_id))
                
                return result
                
            except Exception as e:
                # Log error
                duration = time.time() - start_time
                response_timestamp = datetime.now(timezone.utc).isoformat()
                
                log_data = BotLogData(
                    request_timestamp=request_timestamp,
                    response_timestamp=response_timestamp,
                    user_message=kwargs.get('messages', [{}])[-1].get('content', '') if kwargs.get('messages') else None,
                    system_prompt=kwargs.get('system_prompt'),
                    response_text=f"Error: {str(e)}",
                    input_attachments={
                        "type": "chat",
                        "url": [],
                        "message_count": len(kwargs.get('messages', []))
                    },
                    output_attachments={"type": "error", "content": [str(e)]},
                    chat_history_length=len(kwargs.get('messages', [])),
                    duration=duration,
                    thread_id=thread_id or session_id,
                    additional_metadata={
                        "session_id": session_id,
                        "interaction_type": "chat",
                        "error": str(e),
                        "error_type": type(e).__name__
                    }
                )
                
                asyncio.create_task(supabase_logging_service.log_interaction(log_data, user_id))
                raise
        
        return wrapper
    return decorator
