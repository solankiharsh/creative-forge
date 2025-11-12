"""
Message Utilities
Handles message processing for chat, including base64 conversion for AI providers
"""

import base64
import httpx
import os
from typing import Dict, Any, List
from pathlib import Path
from utils.logger_config import logger


async def prepare_messages_for_ai(
    messages: List[Dict[str, Any]], 
    base_url: str = "http://localhost:8080"
) -> List[Dict[str, Any]]:
    """
    Convert file URLs to base64 for AI providers that require it.
    Only converts when sending to AI, not when storing.
    
    CRITICAL: Ensures XML with file_id is always visible in text content
    (like jaaz does) so the agent can extract file_id for editing.
    
    Args:
        messages: List of messages with potential image URLs
        base_url: Base URL for fetching local files
        
    Returns:
        Messages with base64-encoded images for AI providers
    """
    import re
    import xml.etree.ElementTree as ET
    
    processed_messages = []
    
    for message in messages:
        processed_message = message.copy()
        content = message.get('content', [])
        
        # Handle string content (simple text messages)
        if isinstance(content, str):
            processed_messages.append(processed_message)
            continue
        
        # Handle list content (mixed text/images)
        if isinstance(content, list):
            processed_content = []
            text_content = None
            file_ids_from_images = []
            
            # First pass: Extract text content and file_ids from images
            for item in content:
                if item.get('type') == 'text':
                    text_content = item.get('text', '')
                    # Extract file_ids from XML in text (like jaaz)
                    if '<input_images' in text_content.lower():
                        xml_pattern = r'<input_images[^>]*>.*?</input_images>'
                        xml_matches = re.finditer(xml_pattern, text_content, re.DOTALL | re.IGNORECASE)
                        for match in xml_matches:
                            xml_section = match.group(0)
                            try:
                                root = ET.fromstring(xml_section)
                                images = root.findall('.//image') or root.findall('image')
                                for img in images:
                                    file_id = img.get('file_id') or img.get('fileId')
                                    if file_id:
                                        file_ids_from_images.append(file_id)
                            except:
                                # Fallback regex
                                file_id_pattern = r'file_id=["\']([^"\']+)["\']'
                                found_ids = re.findall(file_id_pattern, xml_section)
                                file_ids_from_images.extend(found_ids)
                elif item.get('type') == 'image_url':
                    # Extract file_id from image_url metadata if available
                    metadata = item.get('_metadata', {})
                    file_id = metadata.get('file_id')
                    if file_id:
                        file_ids_from_images.append(file_id)
            
            # Ensure XML is in text content (critical for agent to see file_id)
            # CRITICAL: Put XML at the BEGINNING of text content (like jaaz) so agent sees it first
            if file_ids_from_images and text_content:
                # Check if XML already exists in text
                if '<input_images' not in text_content.lower():
                    # Add XML at the BEGINNING of text content (like jaaz does)
                    # This ensures agent sees file_id immediately, before any other text
                    xml_section = f'<input_images count="{len(file_ids_from_images)}">'
                    for idx, file_id in enumerate(file_ids_from_images):
                        xml_section += f'\n<image index="{idx + 1}" file_id="{file_id}" />'
                    xml_section += '\n</input_images>\n\n'
                    
                    # Prepend XML to text content (not append) - agent reads from top
                    text_content = xml_section + text_content
                    
                    logger.info(f"✅ Added XML with {len(file_ids_from_images)} file_id(s) at START of text content (jaaz-style)")
                    logger.info(f"   File IDs: {file_ids_from_images}")
                    logger.info(f"   Text preview: {text_content[:200]}...")
                    
                    # Update text item
                    for item in content:
                        if item.get('type') == 'text':
                            item['text'] = text_content
                            break
                else:
                    # XML exists, but ensure it's at the beginning
                    xml_pattern = r'<input_images[^>]*>.*?</input_images>'
                    xml_match = re.search(xml_pattern, text_content, re.DOTALL | re.IGNORECASE)
                    if xml_match:
                        xml_section = xml_match.group(0)
                        # Remove XML from current position
                        text_without_xml = text_content.replace(xml_section, '').strip()
                        # Put XML at the beginning
                        text_content = xml_section + '\n\n' + text_without_xml
                        
                        # Update text item
                        for item in content:
                            if item.get('type') == 'text':
                                item['text'] = text_content
                                break
                        
                        logger.info(f"✅ Moved XML to START of text content")
                    else:
                        logger.info(f"✅ XML already present in text content with file_ids")
            elif file_ids_from_images:
                # No text content, create it with XML
                text_content = f'<input_images count="{len(file_ids_from_images)}">'
                for idx, file_id in enumerate(file_ids_from_images):
                    text_content += f'\n<image index="{idx + 1}" file_id="{file_id}" />'
                text_content += '\n</input_images>'
                
                # Add text item at the beginning
                processed_content.insert(0, {
                    'type': 'text',
                    'text': text_content
                })
                logger.info(f"✅ Created text content with XML for {len(file_ids_from_images)} file_id(s)")
            
            # Second pass: Process images and add all content items
            for item in content:
                if item.get('type') == 'text':
                    # Add text content (which now includes XML if we added it)
                    processed_content.append(item)
                    continue
                elif item.get('type') == 'image_url':
                    image_url = item.get('image_url', {}).get('url', '')
                    
                    # Skip if already base64
                    if image_url.startswith('data:image'):
                        processed_content.append(item)
                        continue
                    
                    # Convert all HTTP/HTTPS URLs to base64 (including Supabase URLs)
                    # OpenAI's API can timeout when downloading from external URLs, so we convert them to base64
                    if image_url.startswith('http://') or image_url.startswith('https://'):
                        # Convert to base64 to avoid OpenAI download timeouts
                        try:
                            logger.info(f"📥 Converting URL to base64 for AI provider: {image_url[:100]}...")
                            base64_url = await convert_url_to_base64(image_url, base_url)
                            processed_content.append({
                                'type': 'image_url',
                                'image_url': {
                                    'url': base64_url,
                                    'detail': item.get('image_url', {}).get('detail', 'high')
                                }
                            })
                            logger.info(f"✅ Successfully converted URL to base64")
                        except Exception as e:
                            logger.error(f"❌ Failed to convert URL to base64: {e}, skipping image")
                            # Skip this image if conversion fails to avoid OpenAI timeout errors
                            continue
                    
                    # If it's a local file reference (/api/file/...), convert to base64
                    elif image_url.startswith('/api/file/'):
                        try:
                            base64_url = await convert_url_to_base64(image_url, base_url)
                            processed_content.append({
                                'type': 'image_url',
                                'image_url': {
                                    'url': base64_url,
                                    'detail': item.get('image_url', {}).get('detail', 'high')
                                }
                            })
                        except Exception as e:
                            logger.error(f"Failed to convert local file to base64: {e}")
                            # Skip this image if conversion fails
                            continue
                    else:
                        processed_content.append(item)
                else:
                    processed_content.append(item)
            
            processed_message['content'] = processed_content
        
        processed_messages.append(processed_message)
    
    return processed_messages


async def convert_url_to_base64(file_url: str, base_url: str) -> str:
    """
    Convert a file URL to base64 data URL
    
    Args:
        file_url: File URL (local or external)
        base_url: Base URL for local file fetching
        
    Returns:
        Base64 data URL (data:image/...;base64,...)
    """
    try:
        # Try to read from local filesystem first (fastest)
        if file_url.startswith('/api/file/'):
            filename = file_url.replace('/api/file/', '')
            
            # Check in user_data/files directory
            file_path = Path(f"./server/user_data/files/{filename}")
            if not file_path.exists():
                # Try without ./server prefix
                file_path = Path(f"user_data/files/{filename}")
            
            if file_path.exists():
                with open(file_path, 'rb') as f:
                    file_data = f.read()
                
                # Determine MIME type from extension
                ext = file_path.suffix.lower()
                mime_type = {
                    '.jpg': 'image/jpeg',
                    '.jpeg': 'image/jpeg',
                    '.png': 'image/png',
                    '.gif': 'image/gif',
                    '.webp': 'image/webp',
                    '.bmp': 'image/bmp',
                    '.svg': 'image/svg+xml'
                }.get(ext, 'image/jpeg')
                
                base64_data = base64.b64encode(file_data).decode('utf-8')
                return f"data:{mime_type};base64,{base64_data}"
        
        # Fallback: Fetch via HTTP
        full_url = f"{base_url}{file_url}" if file_url.startswith('/') else file_url
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(full_url)
            response.raise_for_status()
            
            content_type = response.headers.get('content-type', 'image/jpeg')
            base64_data = base64.b64encode(response.content).decode('utf-8')
            return f"data:{content_type};base64,{base64_data}"
            
    except Exception as e:
        logger.error(f"Error converting URL to base64: {e}")
        raise


def strip_base64_for_storage(message: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove base64 data from message before storing in database.
    Keep only file references for efficient storage.
    ✅ FIX: Also converts CDN URLs to Supabase URLs in markdown content.
    
    Args:
        message: Message with potential base64 images
        
    Returns:
        Message with file references instead of base64, and CDN URLs converted to Supabase URLs
    """
    stored_message = message.copy()
    content = message.get('content', [])
    
    # Handle string content (markdown with image URLs)
    if isinstance(content, str):
        # ✅ FIX: Convert CDN URLs to Supabase URLs in markdown
        content = convert_cdn_urls_in_markdown(content)
        stored_message['content'] = content
        return stored_message
    
    # Handle list content
    if isinstance(content, list):
        stored_content = []
        for item in content:
            if item.get('type') == 'image_url':
                image_url = item.get('image_url', {}).get('url', '')
                
                # ✅ FIX: Convert CDN URLs to Supabase URLs using utility function
                from utils.url_utils import is_cdn_url
                
                if is_cdn_url(image_url):
                    logger.info(f"🔄 Converting CDN URL to Supabase URL in message: {image_url[:100]}...")
                    # Extract filename from CDN URL or use file_id
                    metadata = item.get('_metadata', {})
                    file_id = metadata.get('file_id', '')
                    if file_id:
                        # Construct Supabase URL from file_id
                        # Note: This is async, but we're in a sync function
                        # The actual conversion will happen when message is saved
                        image_url = f'/api/file/{file_id}'  # Will be converted to Supabase URL later
                        logger.info(f"✅ Converted to file reference: {image_url}")
                
                # If it's base64, try to extract file reference
                if image_url.startswith('data:image'):
                    # Try to find file_id in metadata
                    metadata = item.get('_metadata', {})
                    file_id = metadata.get('file_id')
                    
                    if file_id:
                        # Store file reference instead of base64
                        stored_content.append({
                            'type': 'image_url',
                            'image_url': {
                                'url': f'/api/file/{file_id}',
                                'detail': item.get('image_url', {}).get('detail', 'high')
                            },
                            '_metadata': metadata
                        })
                    else:
                        # No file reference found, skip image
                        logger.warning("Skipping base64 image without file_id in storage")
                        continue
                else:
                    # Already a file reference or external URL, keep as-is
                    stored_content.append(item)
            elif item.get('type') == 'text':
                # ✅ FIX: Convert CDN URLs in text/markdown content
                text_content = item.get('text', '')
                if isinstance(text_content, str):
                    text_content = convert_cdn_urls_in_markdown(text_content)
                    stored_content.append({
                        'type': 'text',
                        'text': text_content
                    })
                else:
                    stored_content.append(item)
            else:
                stored_content.append(item)
        
        stored_message['content'] = stored_content
    
    return stored_message


def convert_cdn_urls_in_markdown(content: str) -> str:
    """
    Convert CDN URLs to Supabase URLs in markdown image syntax.
    
    Pattern: ![alt](cdn_url) -> ![alt](supabase_url)
    
    Uses utility function for flexible CDN URL detection and filename extraction.
    
    Args:
        content: Markdown content with potential CDN URLs
        
    Returns:
        Content with CDN URLs converted to file references (will be resolved to Supabase URLs later)
    """
    import re
    from utils.url_utils import is_cdn_url, extract_filename_from_cdn_url
    
    # Pattern to match markdown image syntax: ![alt](url)
    markdown_image_pattern = r'!\[([^\]]*)\]\(([^)]+)\)'
    
    def replace_url(match):
        alt_text = match.group(1)
        url = match.group(2)
        
        # Check if URL is a CDN URL using utility function
        if is_cdn_url(url):
            logger.info(f"🔄 Found CDN URL in markdown: {url[:100]}...")
            # Try to extract filename from CDN URL using utility function
            filename = extract_filename_from_cdn_url(url)
            if filename:
                # Convert to file reference (will be converted to Supabase URL when message is loaded)
                new_url = f'/api/file/{filename}'
                logger.info(f"✅ Converted CDN URL to file reference: {new_url}")
                return f'![{alt_text}]({new_url})'
            else:
                # Can't extract filename, keep original URL (will be handled by storage_service)
                logger.warning(f"⚠️ Could not extract filename from CDN URL: {url[:100]}...")
                return match.group(0)  # Return original
        
        # Not a CDN URL, keep as-is
        return match.group(0)
    
    # Replace all CDN URLs in markdown image syntax
    converted_content = re.sub(markdown_image_pattern, replace_url, content)
    
    return converted_content


def extract_file_references(message: Dict[str, Any]) -> List[str]:
    """
    Extract all file references from a message
    
    Args:
        message: Message with potential file references
        
    Returns:
        List of file IDs
    """
    file_refs = []
    content = message.get('content', [])
    
    if isinstance(content, list):
        for item in content:
            if item.get('type') == 'image_url':
                image_url = item.get('image_url', {}).get('url', '')
                
                # Extract file ID from URL
                if image_url.startswith('/api/file/'):
                    file_id = image_url.replace('/api/file/', '')
                    file_refs.append(file_id)
                elif '_metadata' in item:
                    file_id = item['_metadata'].get('file_id')
                    if file_id:
                        file_refs.append(file_id)
    
    return file_refs

