"""
Auto-call editing tool when file_id is detected in messages.
This bypasses the agent's decision-making for editing requests.
"""

import re
import xml.etree.ElementTree as ET
from typing import List, Dict, Any, Optional, Tuple
from utils.logger_config import logger


def extract_file_ids_from_message(content: Any) -> List[str]:
    """
    Extract file_ids from message content (string or list format).
    
    Args:
        content: Message content (string or list of content items)
        
    Returns:
        List of file_ids found
    """
    file_ids = []
    
    if isinstance(content, str):
        # Check for XML in string
        xml_pattern = r'<input_images[^>]*>.*?</input_images>'
        xml_matches = re.finditer(xml_pattern, content, re.DOTALL | re.IGNORECASE)
        for match in xml_matches:
            xml_section = match.group(0)
            try:
                root = ET.fromstring(xml_section)
                images = root.findall('.//image') or root.findall('image')
                for img in images:
                    file_id = img.get('file_id') or img.get('fileId')
                    if file_id:
                        file_ids.append(file_id)
            except:
                # Fallback regex
                file_id_pattern = r'file_id=["\']([^"\']+)["\']'
                found_ids = re.findall(file_id_pattern, xml_section)
                file_ids.extend(found_ids)
    
    elif isinstance(content, list):
        # Check text items in list
        for item in content:
            if item.get('type') == 'text':
                text = item.get('text', '')
                xml_pattern = r'<input_images[^>]*>.*?</input_images>'
                xml_matches = re.finditer(xml_pattern, text, re.DOTALL | re.IGNORECASE)
                for match in xml_matches:
                    xml_section = match.group(0)
                    try:
                        root = ET.fromstring(xml_section)
                        images = root.findall('.//image') or root.findall('image')
                        for img in images:
                            file_id = img.get('file_id') or img.get('fileId')
                            if file_id:
                                file_ids.append(file_id)
                    except:
                        file_id_pattern = r'file_id=["\']([^"\']+)["\']'
                        found_ids = re.findall(file_id_pattern, xml_section)
                        file_ids.extend(found_ids)
            elif item.get('type') == 'image_url':
                # Check metadata
                metadata = item.get('_metadata', {})
                file_id = metadata.get('file_id')
                if file_id:
                    file_ids.append(file_id)
    
    return file_ids


def should_auto_call_editing_tool(messages: List[Dict[str, Any]]) -> Tuple[bool, List[str], str]:
    """
    Determine if we should automatically call the editing tool.
    
    Args:
        messages: List of message dicts
        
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
    
    # Extract user's prompt
    prompt = ""
    if isinstance(content, str):
        # Remove XML and base64
        prompt = re.sub(r'<input_images[^>]*>.*?</input_images>', '', content, flags=re.DOTALL | re.IGNORECASE)
        prompt = re.sub(r'data:image/[^;]+;base64,[A-Za-z0-9+/=]+', '', prompt)
    elif isinstance(content, list):
        # Get text from text items
        text_parts = []
        for item in content:
            if item.get('type') == 'text':
                text = item.get('text', '')
                # Remove XML
                text = re.sub(r'<input_images[^>]*>.*?</input_images>', '', text, flags=re.DOTALL | re.IGNORECASE)
                text_parts.append(text)
        prompt = ' '.join(text_parts)
    
    # Clean up whitespace
    prompt = prompt.strip()
    
    # If prompt is empty or very short, use a default
    if not prompt or len(prompt) < 3:
        prompt = "edit this image"
    
    logger.info(f"🔍 Auto-call check: Found {len(file_ids)} file_id(s), prompt: '{prompt[:100]}...'")
    
    return True, file_ids, prompt


async def call_editing_tool_directly(
    file_ids: List[str],
    user_prompt: str,
    canvas_id: str,
    session_id: str,
) -> Optional[str]:
    """
    Directly call the editing tool, bypassing the agent entirely.
    
    Args:
        file_ids: File IDs to use
        user_prompt: User's editing prompt
        canvas_id: Canvas ID
        session_id: Session ID
        
    Returns:
        Result message if successful, None otherwise
    """
    try:
        from tools.utils.image_generation_core import generate_image_with_provider
        from nanoid import generate
        
        logger.info(f"🚀 Calling editing tool directly with file_ids: {file_ids}")
        
        # Generate a fake tool_call_id for tracking
        tool_call_id = f"auto_call_{generate(size=10)}"
        
        # Call the image generation directly
        result = await generate_image_with_provider(
            canvas_id=canvas_id,
            session_id=session_id,
            provider='gemini',
            model='gemini-2.5-flash-image-preview',
            prompt=user_prompt,
            aspect_ratio='1:1',
            input_images=file_ids,
        )
        
        logger.info(f"✅ Direct tool call completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"❌ Direct tool call failed: {e}")
        logger.exception("Full traceback:")
        return None


async def inject_tool_call_message(
    messages: List[Dict[str, Any]],
    file_ids: List[str],
    user_prompt: str,
) -> List[Dict[str, Any]]:
    """
    Inject a tool call message into the message history to force the tool execution.
    
    This creates a fake assistant message with a tool call, which will trigger
    the tool execution in the langgraph flow.
    
    Args:
        messages: Original message list
        file_ids: File IDs to use
        user_prompt: User's editing prompt
        
    Returns:
        Modified message list with injected tool call
    """
    # Create a tool call message that will force execution
    # Format: Assistant message with tool_calls (OpenAI format)
    import json
    
    tool_call_message = {
        'role': 'assistant',
        'content': None,
        'tool_calls': [
            {
                'id': f'auto_call_{file_ids[0][:10]}',
                'type': 'function',
                'function': {
                    'name': 'generate_image_by_google_gemini_2_5_flash',
                    'arguments': json.dumps({
                        'prompt': user_prompt,
                        'reference_images': file_ids,
                        'aspect_ratio': '1:1',
                    })
                }
            }
        ]
    }
    
    # Add the tool call message after the user message
    modified_messages = messages.copy()
    modified_messages.append(tool_call_message)
    
    logger.info(f"✅ Injected tool call message for {len(file_ids)} file_id(s)")
    
    return modified_messages

