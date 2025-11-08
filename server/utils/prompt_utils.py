"""
Prompt Utility Functions
Handles prompt source selection between Langfuse (prod) and local prompts (dev)
"""

import os
from typing import Callable, Any, Dict
from utils.logger_config import logger


def should_use_langfuse() -> bool:
    """
    Determine if Langfuse should be used based on PROMPT_MODE environment variable.
    
    Returns:
        bool: True if should use Langfuse (prod mode), False if should use local prompts (dev mode)
    """
    prompt_mode = os.getenv("PROMPT_MODE", "prod").lower()
    return prompt_mode == "prod"


def get_prompt_with_fallback(
    langfuse_client: Any,
    langfuse_prompt_name: str,
    local_prompt_func: Callable,
    compile_params: Dict[str, Any] = None,
    prompt_type: str = "system"
) -> str:
    """
    Get prompt from Langfuse (if prod mode) or local prompts (if dev mode) with automatic fallback.
    
    Args:
        langfuse_client: Initialized Langfuse client instance
        langfuse_prompt_name: Name of the prompt in Langfuse (e.g., "campaign_description_generator/system_prompt")
        local_prompt_func: Function that returns the local fallback prompt (can be a lambda with captured vars)
        compile_params: Optional dictionary of parameters for Langfuse's compile() method
        prompt_type: Type of prompt for logging ("system" or "user")
        
    Returns:
        str: The compiled prompt string
        
    Note:
        - compile_params are ONLY used for Langfuse's compile() method
        - local_prompt_func should be a lambda that captures all needed variables
        - Example: lambda: get_user_prompt(product_name, product_document)
    """
    prompt_mode = os.getenv("PROMPT_MODE", "prod").lower()
    
    # DEV MODE: Use local prompts directly, skip Langfuse
    if prompt_mode == "dev":
        logger.info(f"[PROMPT_MODE=dev] Using local {prompt_type} prompt (Langfuse skipped)")
        # Local function is a lambda with captured variables - just call it
        return local_prompt_func()
    
    # PROD MODE: Try Langfuse first, fallback to local on error
    try:
        logger.debug(f"[PROMPT_MODE=prod] Attempting to fetch {prompt_type} prompt from Langfuse: {langfuse_prompt_name}")
        prompt = langfuse_client.get_prompt(name=langfuse_prompt_name)
        
        # compile_params are for Langfuse's compile() method
        if compile_params:
            compiled_prompt = prompt.compile(**compile_params)
        else:
            compiled_prompt = prompt.compile()
            
        logger.info(f"[PROMPT_MODE=prod] Successfully loaded {prompt_type} prompt from Langfuse")
        return compiled_prompt
        
    except Exception as e:
        logger.warning(f"[PROMPT_MODE=prod] Langfuse fetch failed for '{langfuse_prompt_name}': {e}")
        logger.info(f"[PROMPT_MODE=prod] Falling back to local {prompt_type} prompt")
        
        # Local function is a lambda with captured variables - just call it
        return local_prompt_func()
