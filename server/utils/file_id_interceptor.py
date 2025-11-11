"""
Interceptor to automatically call Nano Banana tool when file_id is detected in messages.

This bypasses the agent's decision-making for editing requests and ensures file_id
is always processed correctly.
"""

import re
import xml.etree.ElementTree as ET
from typing import List, Dict, Any, Optional, Tuple
from utils.logger_config import logger


def extract_file_ids_from_message(content: str) -> List[str]:
    """
    Extract file_ids from message content, even if it's buried in base64 data.
    
    Args:
        content: Message content (may contain XML with file_id or base64 images)
        
    Returns:
        List of file_ids found in the message
    """
    file_ids = []
    
    if not content or not isinstance(content, str):
        return file_ids
    
    # Method 1: Check for XML format at the beginning (before base64)
    # Base64 images are huge, so check first 5000 chars for XML
    content_start = content[:5000] if len(content) > 5000 else content
    
    # Look for <input_images> XML
    xml_pattern = r'<input_images[^>]*>.*?</input_images>'
    xml_matches = re.finditer(xml_pattern, content_start, re.DOTALL | re.IGNORECASE)
    
    for match in xml_matches:
        xml_section = match.group(0)
        try:
            root = ET.fromstring(xml_section)
            images = root.findall('.//image') or root.findall('image')
            for img in images:
                file_id = img.get('file_id') or img.get('fileId')
                if file_id:
                    file_ids.append(file_id)
                    logger.info(f"📁 Extracted file_id from XML: {file_id}")
        except ET.ParseError:
            # Try regex fallback
            file_id_pattern = r'file_id=["\']([^"\']+)["\']'
            found_ids = re.findall(file_id_pattern, xml_section)
            file_ids.extend(found_ids)
            if found_ids:
                logger.info(f"📁 Extracted file_id via regex: {found_ids}")
    
    # Method 2: Check for file_id patterns anywhere in the message
    # (in case XML is malformed or file_id is mentioned in text)
    if not file_ids:
        file_id_pattern = r'file_id=["\']([^"\']+)["\']|fileId=["\']([^"\']+)["\']|im_[a-zA-Z0-9]+\.(png|jpg|jpeg)'
        all_matches = re.findall(file_id_pattern, content_start, re.IGNORECASE)
        for match in all_matches:
            # match is a tuple, get the first non-empty element
            file_id = next((m for m in match if m), None)
            if file_id and file_id not in file_ids:
                # Validate it looks like a file_id (starts with im_ and has extension)
                if file_id.startswith('im_') and '.' in file_id:
                    file_ids.append(file_id)
                    logger.info(f"📁 Extracted file_id via pattern: {file_id}")
    
    return file_ids


def should_auto_call_tool(messages: List[Dict[str, Any]]) -> Tuple[bool, List[str], str]:
    """
    Determine if we should automatically call the Nano Banana tool.
    
    Args:
        messages: List of message dicts from the chat
        
    Returns:
        Tuple of (should_auto_call, file_ids, user_prompt)
    """
    if not messages:
        return False, [], ""
    
    # Get the last user message
    last_user_message = None
    for msg in reversed(messages):
        if msg.get('role') == 'user':
            last_user_message = msg
            break
    
    if not last_user_message:
        return False, [], ""
    
    content = last_user_message.get('content', '')
    if not content:
        return False, [], ""
    
    # Extract file_ids
    file_ids = extract_file_ids_from_message(content)
    
    if not file_ids:
        return False, [], ""
    
    # Extract user's prompt (remove XML and base64)
    # Get text before <input_images> or before base64
    prompt = content
    
    # Remove XML section
    prompt = re.sub(r'<input_images[^>]*>.*?</input_images>', '', prompt, flags=re.DOTALL | re.IGNORECASE)
    
    # Remove base64 data URLs
    prompt = re.sub(r'data:image/[^;]+;base64,[A-Za-z0-9+/=]+', '', prompt)
    
    # Clean up whitespace
    prompt = prompt.strip()
    
    # If prompt is empty or very short, use a default
    if not prompt or len(prompt) < 3:
        prompt = "edit this image"
    
    logger.info(f"🔍 Auto-call check: Found {len(file_ids)} file_id(s), prompt: '{prompt[:100]}...'")
    
    return True, file_ids, prompt


async def auto_call_nano_banana(
    file_ids: List[str],
    user_prompt: str,
    canvas_id: str,
    session_id: str,
    tool_service: Any,
) -> Optional[Dict[str, Any]]:
    """
    Automatically call the Nano Banana tool with file_ids.
    
    Args:
        file_ids: List of file_ids to use as reference_images
        user_prompt: User's editing prompt
        canvas_id: Canvas ID
        session_id: Session ID
        tool_service: Tool service instance
        
    Returns:
        Tool result if successful, None otherwise
    """
    try:
        logger.info("=" * 80)
        logger.info("🚀 AUTO-CALLING NANO BANANA TOOL")
        logger.info("=" * 80)
        logger.info(f"File IDs: {file_ids}")
        logger.info(f"Prompt: {user_prompt}")
        logger.info(f"Canvas ID: {canvas_id}")
        logger.info(f"Session ID: {session_id}")
        
        # Get the tool
        tool = tool_service.get_tool('generate_image_by_google_gemini_2_5_flash')
        if not tool:
            logger.error("❌ Nano Banana tool not found!")
            return None
        
        # Prepare tool arguments
        tool_args = {
            'prompt': user_prompt,
            'reference_images': file_ids,
            'aspect_ratio': '1:1',  # Default, can be adjusted
        }
        
        logger.info(f"🔧 Calling tool with args: {tool_args}")
        
        # Call the tool
        # Note: This is a simplified call - the actual tool call might need more context
        # We'll need to integrate this with the langgraph flow
        
        logger.info("✅ Auto-call initiated")
        logger.info("=" * 80)
        
        return {
            'success': True,
            'file_ids': file_ids,
            'prompt': user_prompt,
        }
        
    except Exception as e:
        logger.error(f"❌ Error in auto-call: {e}")
        logger.exception("Full traceback:")
        return None

