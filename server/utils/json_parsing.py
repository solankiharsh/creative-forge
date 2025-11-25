"""
Consolidated JSON parsing utilities for creative-forge.

This module provides utilities for parsing JSON from LLM responses,
handling various formats including markdown code blocks, mixed text,
and already-parsed objects.

Adapted from content-studio for creative-forge-new.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from typing import Any, Dict, Optional

from utils.logger_config import logger

# Regex patterns for JSON extraction
_GENERIC_CODE_BLOCK_RE = re.compile(r"```(?:[^`\n]*)?\s*(.*?)```", re.DOTALL)
_JSON_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)


def clean_json_response(text: str) -> str:
    """
    Remove markdown JSON formatting from response and extract JSON content.
    
    Handles cases where:
    - Response starts with ```json (with or without newline)
    - Response contains JSON in a code block
    - There's trailing content after the closing ```
    
    Args:
        text: Text that may contain markdown JSON formatting
        
    Returns:
        Cleaned text containing only the JSON content
    """
    # Remove leading markdown code block marker
    text = text.strip()
    
    # Handle ```json or ```json\n at the start
    if text.startswith("```json"):
        # Remove ```json and any following whitespace/newline
        text = re.sub(r'^```json\s*', '', text, flags=re.MULTILINE)
    
    # Handle plain ``` at the start
    elif text.startswith("```"):
        text = re.sub(r'^```\s*', '', text, flags=re.MULTILINE)
    
    # Remove trailing ``` and any content after it
    # Find the last occurrence of ``` and remove it and everything after
    last_code_block = text.rfind("```")
    if last_code_block != -1:
        text = text[:last_code_block]
    
    # Find the first { or [ to locate the start of JSON
    # This handles cases where there might be leading text
    json_start = -1
    open_char = None
    for i, char in enumerate(text):
        if char in ['{', '[']:
            json_start = i
            open_char = char
            close_char = '}' if char == '{' else ']'
            break
    
    if json_start == -1:
        # No JSON found, return stripped text
        return text.strip()
    
    # Extract from the first { or [ onwards
    text = text[json_start:]
    
    # Find the matching closing brace/bracket by counting brackets
    # This ensures we only extract the complete JSON object/array
    bracket_count = 0
    json_end = -1
    in_string = False
    escape_next = False
    
    for i, char in enumerate(text):
        if escape_next:
            escape_next = False
            continue
        
        if char == '\\':
            escape_next = True
            continue
        
        if char == '"' and not escape_next:
            in_string = not in_string
            continue
        
        if not in_string:
            if char == open_char:
                bracket_count += 1
            elif char == close_char:
                bracket_count -= 1
                if bracket_count == 0:
                    json_end = i + 1
                    break
    
    # If we found a matching closing brace, extract only that portion
    if json_end != -1:
        text = text[:json_end]
    
    # Clean up common JSON issues
    # Remove trailing commas before closing braces/brackets (fixes "Expecting property name" errors)
    text = re.sub(r',(\s*[}\]])', r'\1', text)
    
    # Fix double quotes in property names (basic attempt)
    # Replace single quotes with double quotes in property names (if not already escaped)
    # This is a simple fix - complex cases may still fail
    
    return text.strip()


def parse_structured_json(raw_text: Any) -> Dict[str, Any]:
    """
    Parse structured JSON content from arbitrary text.
    
    The input may arrive in several shapes:
    * A mapping (already-parsed JSON): returned as a shallow dict copy.
    * A JSON-compatible sequence (e.g. list): wrapped under {"data": ...}
      so downstream code always receives a dictionary.
    * A string containing JSON, possibly wrapped in triple backticks or mixed
      with surrounding prose: we attempt to locate the first JSON object by
      scanning code fences and curly-brace segments, trying each candidate in
      order until parsing succeeds.

    Args:
        raw_text: Text or already-parsed JSON-like object.

    Returns:
        Parsed JSON dictionary.

    Raises:
        ValueError: If no JSON object can be extracted.
    """
    # Handle already-parsed objects
    if isinstance(raw_text, Mapping):
        return dict(raw_text)

    if isinstance(raw_text, Sequence) and not isinstance(raw_text, (str, bytes, bytearray)):
        logger.debug("Wrapping non-mapping sequence into dict under 'data'.")
        return {"data": list(raw_text)}

    # Handle string input
    cleaned = (raw_text or "").strip()
    if not cleaned:
        raise ValueError("Input text is empty.")

    candidates: list[str] = [cleaned]

    code_block_match = _GENERIC_CODE_BLOCK_RE.search(cleaned)
    if code_block_match:
        candidates.append(code_block_match.group(1).strip())

    object_match = _JSON_OBJECT_RE.search(cleaned)
    if object_match:
        candidates.append(object_match.group(0).strip())

    seen: set[str] = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        try:
            result = json.loads(candidate)
        except json.JSONDecodeError:
            continue

        if isinstance(result, dict):
            return result

        logger.debug("Parsed JSON was not an object; wrapping value into dict under 'data'.")
        return {"data": result}

    raise ValueError("Input text did not contain a valid JSON object.")


def parse_json_response(text: str, context: str = "") -> Dict[str, Any]:
    """
    Parse JSON response with proper error handling.
    
    This function provides robust JSON parsing with detailed error messages.
    
    Args:
        text: JSON text to parse (may contain markdown formatting)
        context: Context string for error messages (e.g., "concept card extraction")
        
    Returns:
        Parsed JSON dictionary
        
    Raises:
        ValueError: If JSON parsing fails
    """
    try:
        cleaned = clean_json_response(text)
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in {context}: {str(e)}")
        logger.error(f"Raw response: {text[:500]}")
        raise ValueError(f"Invalid JSON response in {context}: {str(e)}") from e


def extract_json_from_response(response_content: str) -> Dict[str, Any]:
    """
    Extract JSON from LLM response, handling markdown and other formatting.
    
    This is a convenience function that combines multiple parsing strategies.
    It's compatible with existing code that uses this function name.
    
    Args:
        response_content: Raw LLM response text
        
    Returns:
        Parsed JSON dictionary
        
    Raises:
        ValueError: If no valid JSON can be extracted
    """
    if not response_content or not response_content.strip():
        raise ValueError("Empty response content")

    # Try direct JSON parsing first
    try:
        return json.loads(response_content.strip())
    except json.JSONDecodeError:
        pass

    # Try to extract JSON from markdown code blocks
    json_patterns = [
        r'```json\s*(.*?)\s*```',
        r'```\s*(.*?)\s*```',
        r'`(.*?)`'
    ]

    for pattern in json_patterns:
        matches = re.findall(pattern, response_content, re.DOTALL | re.MULTILINE)
        for match in matches:
            try:
                return json.loads(match.strip())
            except json.JSONDecodeError:
                continue

    # Try to find JSON object - improved pattern for nested objects
    json_pattern = r'(\{(?:[^{}]|{[^{}]*})*\})'
    matches = re.findall(json_pattern, response_content, re.DOTALL)

    for match in matches:
        try:
            return json.loads(match.strip())
        except json.JSONDecodeError:
            continue

    # Try to parse markdown key-value format (e.g., **reasoning:** text)
    # This handles cases where LLM returns markdown instead of JSON
    try:
        markdown_json = _parse_markdown_to_json(response_content)
        if markdown_json:
            logger.info("✅ Successfully parsed markdown format to JSON")
            return markdown_json
    except Exception as e:
        logger.debug(f"Markdown parsing failed: {e}")

    # Use the robust parsing function as a last resort
    try:
        return parse_structured_json(response_content)
    except ValueError:
        pass

    # If no JSON found, log the full response and raise error
    logger.error(f"Could not extract JSON from response. Full content: {response_content[:500]}...")
    raise ValueError(f"No valid JSON found in response: {response_content[:100]}...")


def _parse_markdown_to_json(content: str) -> Optional[Dict[str, Any]]:
    """
    Parse markdown-formatted key-value pairs into JSON.
    Handles formats like:
    **reasoning:** text here
    **sketch_visual_description:** text here
    
    Returns:
        Dictionary if successfully parsed, None otherwise
    """
    result = {}
    
    # Pattern to match markdown bold keys followed by values
    # Matches: **key:** value (with optional newlines and whitespace)
    # More flexible pattern that handles multi-line values
    # Updated pattern to handle underscores in keys like "sketch_visual_description"
    pattern = r'\*\*(\w+(?:_\w+)*):\*\*\s*(.*?)(?=\*\*\w+(?:_\w+)*:\*\*|$)'
    matches = re.findall(pattern, content, re.DOTALL | re.MULTILINE)
    
    if not matches:
        # Try alternative pattern without underscores requirement
        pattern2 = r'\*\*([^:]+):\*\*\s*(.*?)(?=\*\*[^:]+:\*\*|$)'
        matches = re.findall(pattern2, content, re.DOTALL | re.MULTILINE)
    
    for key, value in matches:
        key = key.strip().lower()
        value = value.strip()
        # Remove leading/trailing quotes if present
        if value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        elif value.startswith("'") and value.endswith("'"):
            value = value[1:-1]
        # Clean up extra whitespace and newlines
        value = re.sub(r'\n\s+', ' ', value)  # Replace newlines with spaces
        value = re.sub(r'\s+', ' ', value)  # Normalize whitespace
        result[key] = value
    
    # If we found at least one key-value pair, return the result
    if result:
        # Normalize keys to expected format
        normalized = {}
        if 'reasoning' in result:
            normalized['reasoning'] = result['reasoning']
        if 'sketch_visual_description' in result:
            normalized['sketch_visual_description'] = result['sketch_visual_description']
        
        if normalized and len(normalized) >= 2:
            logger.info(f"✅ Parsed markdown format: found keys {list(normalized.keys())}")
            return normalized
    
    return None


def dump_structured_output(structured: Dict[str, Any]) -> str:
    """
    Serialize structured data to indented JSON text.
    
    Args:
        structured: Dictionary to serialize
        
    Returns:
        Pretty-printed JSON string
    """
    return json.dumps(structured, indent=2, ensure_ascii=False)

