"""
Message Utilities
Handles message processing for chat, including base64 conversion for AI providers
"""

import base64
import httpx
import os
from typing import Dict, Any, List
from pathlib import Path
from loguru import logger


async def prepare_messages_for_ai(
    messages: List[Dict[str, Any]], 
    base_url: str = "http://localhost:8080"
) -> List[Dict[str, Any]]:
    """
    Convert file URLs to base64 for AI providers that require it.
    Only converts when sending to AI, not when storing.
    
    Args:
        messages: List of messages with potential image URLs
        base_url: Base URL for fetching local files
        
    Returns:
        Messages with base64-encoded images for AI providers
    """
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
            for item in content:
                if item.get('type') == 'image_url':
                    image_url = item.get('image_url', {}).get('url', '')
                    
                    # Skip if already base64
                    if image_url.startswith('data:image'):
                        processed_content.append(item)
                        continue
                    
                    # If it's a Supabase Storage URL or external URL, leave as-is
                    # (Most AI providers can fetch from public URLs)
                    if image_url.startswith('http://') or image_url.startswith('https://'):
                        # Check if it's a Supabase Storage URL
                        if 'supabase.co/storage' in image_url:
                            processed_content.append(item)
                            continue
                        else:
                            # For other external URLs, try to convert to base64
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
                                logger.warning(f"Failed to convert URL to base64: {e}, using original URL")
                                processed_content.append(item)
                    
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
    
    Args:
        message: Message with potential base64 images
        
    Returns:
        Message with file references instead of base64
    """
    stored_message = message.copy()
    content = message.get('content', [])
    
    # Handle string content
    if isinstance(content, str):
        return stored_message
    
    # Handle list content
    if isinstance(content, list):
        stored_content = []
        for item in content:
            if item.get('type') == 'image_url':
                image_url = item.get('image_url', {}).get('url', '')
                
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
            else:
                stored_content.append(item)
        
        stored_message['content'] = stored_content
    
    return stored_message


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

