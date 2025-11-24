"""
Template Security Utilities
Provides validation and sanitization for template strings to prevent injection attacks.
"""

import re
from typing import Dict, Any, List
from utils.logger_config import logger


def validate_template_string(template: str, allowed_placeholders: List[str] = None) -> bool:
    """
    Validate that a template string only contains safe placeholders.
    
    Args:
        template: The template string to validate
        allowed_placeholders: List of allowed placeholder names (e.g., ['prompt', 'subject'])
        
    Returns:
        True if template is safe, False otherwise
        
    Raises:
        ValueError: If template contains unsafe patterns
    """
    if not isinstance(template, str):
        raise ValueError("Template must be a string")
    
    # Default allowed placeholders
    if allowed_placeholders is None:
        allowed_placeholders = ['prompt', 'subject', 'campaign_topic', 'core_benefits', 
                               'audience', 'proof_elements', 'props_requirements', 
                               'placement', 'allow_symbolic', 'num_concepts']
    
    # Check for dangerous Python format string patterns
    # These patterns could allow attribute access or method calls
    dangerous_patterns = [
        r'\{[^}]*\.__[^}]*\}',  # Attribute access like {obj.__class__}
        r'\{[^}]*\[[^}]*\]\}',  # Indexing like {obj[key]}
        r'\{[^}]*\([^}]*\)\}',  # Method calls like {obj.method()}
        r'\{[^}]*\[[^}]*\]\[[^}]*\]\}',  # Nested indexing
    ]
    
    for pattern in dangerous_patterns:
        if re.search(pattern, template):
            logger.warning(f"⚠️ Dangerous pattern detected in template: {pattern}")
            raise ValueError(f"Template contains unsafe pattern: {pattern}")
    
    # Extract all placeholders from the template
    # Match {placeholder} or {{placeholder}} patterns
    placeholder_pattern = r'\{\{?([^}]+)\}?\}?'
    found_placeholders = re.findall(placeholder_pattern, template)
    
    # Validate each placeholder
    for placeholder in found_placeholders:
        # Remove any formatting specifiers (e.g., {name:>10})
        placeholder_name = placeholder.split(':')[0].split('!')[0].strip()
        
        # Check if placeholder contains dangerous characters
        if any(char in placeholder_name for char in ['.', '[', ']', '(', ')', '__']):
            logger.warning(f"⚠️ Dangerous placeholder detected: {placeholder_name}")
            raise ValueError(f"Placeholder contains unsafe characters: {placeholder_name}")
        
        # Check if placeholder is in allowed list (if provided)
        if allowed_placeholders and placeholder_name not in allowed_placeholders:
            logger.warning(f"⚠️ Unknown placeholder: {placeholder_name}")
            # Don't raise error, just log warning - allow custom placeholders but validate them
    
    return True


def sanitize_template_string(template: str) -> str:
    """
    Sanitize a template string by removing or escaping dangerous patterns.
    
    Args:
        template: The template string to sanitize
        
    Returns:
        Sanitized template string
    """
    if not isinstance(template, str):
        return ""
    
    # Remove any patterns that look like attribute access
    template = re.sub(r'\{[^}]*\.__[^}]*\}', '', template)
    
    # Remove any patterns that look like indexing
    template = re.sub(r'\{[^}]*\[[^}]*\]\}', '', template)
    
    # Remove any patterns that look like method calls
    template = re.sub(r'\{[^}]*\([^}]*\)\}', '', template)
    
    return template


def safe_format_template(template: str, **kwargs) -> str:
    """
    Safely format a template string with provided values.
    Uses string replacement instead of .format() to avoid format string injection.
    
    Args:
        template: The template string
        **kwargs: Values to substitute into the template
        
    Returns:
        Formatted string
    """
    # Validate template first
    try:
        validate_template_string(template, list(kwargs.keys()))
    except ValueError as e:
        logger.error(f"❌ Template validation failed: {e}")
        raise ValueError(f"Unsafe template detected: {e}")
    
    # Use simple string replacement instead of .format()
    # This is safer than .format() which can execute code
    result = template
    for key, value in kwargs.items():
        # Handle both {key} and {{key}} patterns (single and double braces)
        placeholders = [f"{{{key}}}", f"{{{{{key}}}}}"]
        for placeholder in placeholders:
            if placeholder in result:
                # Convert value to string
                safe_value = str(value)
                # Replace the placeholder
                result = result.replace(placeholder, safe_value)
    
    return result


def validate_user_template(template_data: Dict[str, Any]) -> bool:
    """
    Validate a user-provided template object to ensure it's safe.
    
    Args:
        template_data: Template data dictionary containing workflow and prompt_template
        
    Returns:
        True if template is safe
        
    Raises:
        ValueError: If template contains unsafe content
    """
    workflow = template_data.get('workflow', {})
    prompt_template = workflow.get('prompt_template', '')
    
    if not prompt_template:
        return True  # Empty template is safe
    
    # Validate the prompt template string
    validate_template_string(prompt_template)
    
    return True

