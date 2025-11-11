"""
Preprocess user messages to convert file_ids to Supabase URLs before agent sees them.

This prevents the agent from refusing requests because it sees file_ids or localhost URLs.
"""

import re
import xml.etree.ElementTree as ET
from typing import Optional
from services.db_service import db_service
from services.storage_service import storage_service
from utils.logger_config import logger


async def preprocess_message_content(
    content: str,
    canvas_id: Optional[str] = None
) -> str:
    """
    Preprocess message content to convert file_ids in <input_images> XML to Supabase URLs.
    
    This ensures the agent sees proper URLs instead of file_ids, preventing refusals.
    
    Args:
        content: Original message content (may contain <input_images> XML)
        canvas_id: Canvas ID to look up file_ids from
        
    Returns:
        Preprocessed content with file_ids converted to Supabase URLs
    """
    if not content or not canvas_id:
        return content
    
    # Check if message contains <input_images> XML
    if '<input_images' not in content.lower():
        return content
    
    try:
        # Extract <input_images> section
        input_images_pattern = r'<input_images[^>]*>.*?</input_images>'
        matches = re.finditer(input_images_pattern, content, re.DOTALL | re.IGNORECASE)
        
        for match in matches:
            xml_section = match.group(0)
            original_xml = xml_section
            
            # Parse XML
            try:
                root = ET.fromstring(xml_section)
            except ET.ParseError:
                logger.warning(f"⚠️ Failed to parse input_images XML: {xml_section[:100]}")
                continue
            
            # Find all <image> tags
            images = root.findall('.//image') or root.findall('image')
            
            if not images:
                continue
            
            # Load canvas data to get file URLs
            canvas = await db_service.get_canvas_data(canvas_id)
            if not canvas:
                logger.warning(f"⚠️ Canvas {canvas_id} not found for file_id conversion")
                continue
            
            canvas_data = canvas.get('data', {})
            files = canvas_data.get('files', {})
            
            # Convert each file_id to Supabase URL
            converted_count = 0
            for image_elem in images:
                file_id = image_elem.get('file_id') or image_elem.get('fileId')
                if not file_id:
                    continue
                
                # Try to find file in canvas files
                file_data = None
                
                # Try exact match first (with extension)
                if file_id in files:
                    file_data = files[file_id]
                else:
                    # Try without extension
                    file_id_no_ext = file_id.split('.')[0]
                    if file_id_no_ext in files:
                        file_data = files[file_id_no_ext]
                    else:
                        # Try partial match
                        for fid, fdata in files.items():
                            if fid.startswith(file_id_no_ext) or file_id_no_ext in fid:
                                file_data = fdata
                                break
                
                if file_data:
                    # Get URL from file data
                    url = file_data.get('dataURL', '')
                    
                    # If it's a localhost URL, convert to Supabase URL
                    if url.startswith('http://localhost') or url.startswith('/api/file/'):
                        # Try to get Supabase URL
                        try:
                            # Extract filename from file_id
                            filename = file_id if '.' in file_id else f"{file_id}.png"
                            supabase_url = await storage_service.get_public_url(f"canvases/{filename}")
                            url = supabase_url
                            logger.info(f"✅ Converted localhost URL to Supabase URL: {url[:100]}...")
                        except Exception as e:
                            logger.warning(f"⚠️ Failed to get Supabase URL for {file_id}: {e}")
                            # Keep original URL
                    elif not url.startswith('http'):
                        # If it's not a full URL, try to construct Supabase URL
                        try:
                            filename = file_id if '.' in file_id else f"{file_id}.png"
                            supabase_url = await storage_service.get_public_url(f"canvases/{filename}")
                            url = supabase_url
                            logger.info(f"✅ Constructed Supabase URL: {url[:100]}...")
                        except Exception as e:
                            logger.warning(f"⚠️ Failed to construct Supabase URL for {file_id}: {e}")
                    
                    # Update XML attribute - replace file_id with url attribute
                    if url:
                        # Remove file_id attribute and add url attribute
                        image_elem.attrib.pop('file_id', None)
                        image_elem.attrib.pop('fileId', None)
                        image_elem.set('url', url)
                        converted_count += 1
                        logger.info(f"📁 Converted file_id {file_id} to URL in XML")
            
            if converted_count > 0:
                # Reconstruct XML
                new_xml = ET.tostring(root, encoding='unicode')
                # Replace in original content
                content = content.replace(original_xml, new_xml)
                logger.info(f"✅ Preprocessed message: converted {converted_count} file_id(s) to URLs")
        
        return content
        
    except Exception as e:
        logger.error(f"❌ Error preprocessing message: {e}")
        # Return original content on error
        return content

