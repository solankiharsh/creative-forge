"""
Canvas Placeholder Service

Handles creation and management of placeholder elements for image editing operations.
Placeholders show a blurred version of the original image with loading animation
while the edited image is being generated.
"""

import json
import os
import time
from typing import Dict, Any, Optional, Tuple
from services.db_service import db_service
from services.websocket_service import send_to_websocket
from utils.logger_config import logger
from services.canvas_saving_service import canvas_saving_service


async def create_editing_placeholder(
    session_id: str,
    canvas_id: str,
    original_element_id: str,
    original_file_id: str,
    width: int,
    height: int,
    x: float,
    y: float,
) -> str:
    """
    Create a placeholder element for image editing
    
    Args:
        session_id: Session ID
        canvas_id: Canvas ID
        original_element_id: ID of the original image element being edited
        original_file_id: File ID of the original image
        width: Width of the placeholder (should match original)
        height: Height of the placeholder (should match original)
        x: X position (should match original)
        y: Y position (should match original)
        
    Returns:
        placeholder_element_id: ID of the created placeholder element
    """
    logger.info(f"🎨 Creating editing placeholder for element {original_element_id}")
    
    async with canvas_saving_service.lock_manager.lock_canvas(canvas_id):
        canvas = await db_service.get_canvas_data(canvas_id)
        if canvas is None:
            canvas = {'data': {}}
        
        canvas_data = canvas.get('data', {})
        if 'elements' not in canvas_data:
            canvas_data['elements'] = []
        if 'files' not in canvas_data:
            canvas_data['files'] = {}
        
        # Create placeholder element ID
        placeholder_element_id = f"placeholder_{original_element_id}_{int(time.time() * 1000)}"
        placeholder_file_id = f"placeholder_{original_file_id}"
        
        # Create placeholder element (same position and size as original)
        placeholder_element = {
            "id": placeholder_element_id,
            "type": "image",
            "x": x,
            "y": y,
            "width": float(width),
            "height": float(height),
            "angle": 0,
            "strokeColor": "#000000",
            "backgroundColor": "transparent",
            "fillStyle": "solid",
            "strokeWidth": 1,
            "strokeStyle": "solid",
            "roughness": 1,
            "opacity": 100,
            "groupIds": [],
            "frameId": None,
            "roundness": None,
            "seed": int(time.time() * 1000) % 1000000,
            "versionNonce": int(time.time() * 1000) % 1000000,
            "isDeleted": False,
            "updated": int(time.time() * 1000),
            "status": "loading",  # Special status for placeholder
            "points": [[0, 0], [float(width), float(height)]],
            "lastCommittedPoint": None,
            "startBinding": None,
            "endBinding": None,
            "startArrowhead": None,
            "endArrowhead": None,
            "boundElements": None,
            "fileId": placeholder_file_id,
            "link": None,
            "customData": {
                "isPlaceholder": True,
                "originalElementId": original_element_id,
                "originalFileId": original_file_id,
                "loadingAnimation": True,
            },
        }
        
        # Get the original file URL to use for placeholder (blurred version)
        original_file_data = files.get(original_file_id, {})
        original_file_url = original_file_data.get('dataURL', '')
        
        # If no URL found, try to construct it from file_id
        if not original_file_url:
            from services.storage_service import storage_service
            try:
                original_file_url = await storage_service.get_public_url(f"canvases/{original_file_id}")
            except:
                # Fallback to local file service
                port = os.getenv('BACKEND_PORT', '57988')
                original_file_url = f"http://localhost:{port}/api/file/{original_file_id}"
        
        # Create placeholder file data (uses original image URL - will be blurred via CSS)
        placeholder_file_data = {
            'mimeType': original_file_data.get('mimeType', 'image/png'),
            'id': placeholder_file_id,
            'dataURL': original_file_url,  # Use original image URL (will be blurred via CSS)
            'created': int(time.time() * 1000),
            'isPlaceholder': True,
            'originalFileId': original_file_id,
        }
        
        # Add placeholder to canvas
        canvas_data['elements'].append(placeholder_element)
        canvas_data['files'][placeholder_file_id] = placeholder_file_data
        
        # Save to database
        await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data))
        logger.info(f"✅ Placeholder created: {placeholder_element_id}")
        
        # Broadcast placeholder creation
        await send_to_websocket(session_id, {
            'type': 'image_placeholder_created',
            'session_id': session_id,
            'canvas_id': canvas_id,
            'element': placeholder_element,
            'file': placeholder_file_data,
            'original_element_id': original_element_id,
        })
        
        return placeholder_element_id


async def create_new_image_placeholder(
    session_id: str,
    canvas_id: str,
    aspect_ratio: str = "1:1",
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> Optional[str]:
    """
    Create a placeholder element for new image generation (not editing)
    
    Args:
        session_id: Session ID
        canvas_id: Canvas ID
        aspect_ratio: Image aspect ratio (e.g., "1:1", "16:9", "4:5")
        width: Optional width (will be calculated from aspect_ratio if not provided)
        height: Optional height (will be calculated from aspect_ratio if not provided)
        
    Returns:
        placeholder_element_id: ID of the created placeholder element, or None if failed
    """
    logger.info(f"🎨 Creating new image placeholder with aspect_ratio={aspect_ratio}")
    
    try:
        # Parse aspect ratio
        if ':' in aspect_ratio:
            ratio_parts = aspect_ratio.split(':')
            if len(ratio_parts) == 2:
                try:
                    ratio_w = float(ratio_parts[0])
                    ratio_h = float(ratio_parts[1])
                    aspect_ratio_value = ratio_w / ratio_h
                except:
                    aspect_ratio_value = 1.0  # Default to square
            else:
                aspect_ratio_value = 1.0
        else:
            aspect_ratio_value = 1.0
        
        # Calculate dimensions (default to 1024x1024 base, scaled by aspect ratio)
        base_size = 1024
        if width and height:
            final_width = width
            final_height = height
        elif aspect_ratio_value >= 1.0:
            # Landscape or square
            final_width = base_size
            final_height = int(base_size / aspect_ratio_value)
        else:
            # Portrait
            final_width = int(base_size * aspect_ratio_value)
            final_height = base_size
        
        async with canvas_saving_service.lock_manager.lock_canvas(canvas_id):
            canvas = await db_service.get_canvas_data(canvas_id)
            if canvas is None:
                canvas = {'data': {}}
            
            canvas_data = canvas.get('data', {})
            if 'elements' not in canvas_data:
                canvas_data['elements'] = []
            if 'files' not in canvas_data:
                canvas_data['files'] = {}
            
            files = canvas_data.get('files', {})
            
            # Create placeholder element ID
            placeholder_element_id = f"placeholder_new_{int(time.time() * 1000)}"
            placeholder_file_id = f"placeholder_new_{int(time.time() * 1000)}"
            
            # Calculate position (center of canvas or next best position)
            from tools.utils.image_canvas_utils import find_next_best_element_position
            x, y = await find_next_best_element_position(canvas_data)
            
            # Create placeholder element
            placeholder_element = {
                "id": placeholder_element_id,
                "type": "image",
                "x": x,
                "y": y,
                "width": float(final_width),
                "height": float(final_height),
                "angle": 0,
                "strokeColor": "#000000",
                "backgroundColor": "#f0f0f0",  # Light gray background for placeholder
                "fillStyle": "solid",
                "strokeWidth": 1,
                "strokeStyle": "solid",
                "roughness": 1,
                "opacity": 100,
                "groupIds": [],
                "frameId": None,
                "roundness": None,
                "seed": int(time.time() * 1000) % 1000000,
                "versionNonce": int(time.time() * 1000) % 1000000,
                "isDeleted": False,
                "updated": int(time.time() * 1000),
                "status": "loading",  # Special status for placeholder
                "points": [[0, 0], [float(final_width), float(final_height)]],
                "lastCommittedPoint": None,
                "startBinding": None,
                "endBinding": None,
                "startArrowhead": None,
                "endArrowhead": None,
                "boundElements": None,
                "fileId": placeholder_file_id,
                "link": None,
                "customData": {
                    "isPlaceholder": True,
                    "isNewImage": True,  # Mark as new image placeholder
                    "loadingAnimation": True,
                    "aspectRatio": aspect_ratio,
                },
            }
            
            # Create placeholder file data with a visible loading placeholder
            # Use a simple SVG converted to data URI for a visible placeholder
            # This creates a light gray rectangle with "Generating..." text
            import base64
            
            # Create a simple SVG placeholder without animations
            # SVG allows us to create a scalable placeholder
            font_size = max(16, min(24, final_width // 20))
            text_y = final_height / 2
            text_x = final_width / 2
            
            svg_content = f'''<svg width="{final_width}" height="{final_height}" xmlns="http://www.w3.org/2000/svg">
                <rect width="100%" height="100%" fill="#f0f0f0" stroke="#d0d0d0" stroke-width="2"/>
                <text x="{text_x}" y="{text_y}" font-family="Arial, sans-serif" font-size="{font_size}" fill="#999999" text-anchor="middle" dominant-baseline="middle">Generating...</text>
            </svg>'''
            
            # Convert SVG to base64 data URI
            svg_bytes = svg_content.encode('utf-8')
            svg_base64 = base64.b64encode(svg_bytes).decode('utf-8')
            placeholder_data_uri = f"data:image/svg+xml;base64,{svg_base64}"
            
            placeholder_file_data = {
                'mimeType': 'image/svg+xml',  # SVG mime type
                'id': placeholder_file_id,
                'dataURL': placeholder_data_uri,
                'created': int(time.time() * 1000),
                'isPlaceholder': True,
                'isNewImage': True,
                'width': final_width,
                'height': final_height,
            }
            
            logger.info(f"🎨 Created visible placeholder: {placeholder_element_id} ({final_width}x{final_height})")
            
            # Add placeholder to canvas
            canvas_data['elements'].append(placeholder_element)
            canvas_data['files'][placeholder_file_id] = placeholder_file_data
            
            # Save to database
            await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data))
            logger.info(f"✅ New image placeholder created: {placeholder_element_id}")
            
            # Broadcast placeholder creation
            await send_to_websocket(session_id, {
                'type': 'image_placeholder_created',
                'session_id': session_id,
                'canvas_id': canvas_id,
                'element': placeholder_element,
                'file': placeholder_file_data,
                'original_element_id': None,  # No original element for new images
            })
            
            return placeholder_element_id
            
    except Exception as e:
        logger.error(f"❌ Failed to create new image placeholder: {e}")
        logger.exception("Full traceback:")
        return None


async def update_placeholder_with_image(
    session_id: str,
    canvas_id: str,
    placeholder_element_id: str,
    new_file_id: str,
    new_file_url: str,
    mime_type: str,
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> None:
    """
    Replace placeholder element with the actual generated image
    
    Args:
        session_id: Session ID
        canvas_id: Canvas ID
        placeholder_element_id: ID of the placeholder element to replace
        new_file_id: File ID of the new image
        new_file_url: URL of the new image
        mime_type: MIME type of the new image
        width: Actual width of the generated image (optional, will preserve aspect ratio if provided)
        height: Actual height of the generated image (optional, will preserve aspect ratio if provided)
    """
    logger.info(f"🔄 Updating placeholder {placeholder_element_id} with image {new_file_id} (dimensions: {width}x{height})")
    
    async with canvas_saving_service.lock_manager.lock_canvas(canvas_id):
        canvas = await db_service.get_canvas_data(canvas_id)
        if canvas is None:
            logger.warning(f"Canvas {canvas_id} not found")
            return
        
        canvas_data = canvas.get('data', {})
        elements = canvas_data.get('elements', [])
        files = canvas_data.get('files', {})
        
        # Find and update placeholder element
        placeholder_found = False
        old_placeholder_file_id = None  # Store the old file ID for cleanup
        
        for element in elements:
            if element.get('id') == placeholder_element_id:
                # Store the old placeholder file ID before updating
                old_placeholder_file_id = element.get('fileId')
                
                # Update element to use new file
                element['fileId'] = new_file_id
                element['status'] = 'saved'
                element['customData'] = element.get('customData', {})
                element['customData']['isPlaceholder'] = False
                element['customData']['loadingAnimation'] = False
                element['updated'] = int(time.time() * 1000)
                
                # Update dimensions to match actual image (preserve natural aspect ratio)
                if width and height:
                    # Use the actual image dimensions directly to preserve natural aspect ratio
                    # This prevents squeezing - the image will display at its natural aspect ratio
                    current_width = element.get('width', 1024)
                    current_height = element.get('height', 1024)
                    
                    # Set dimensions to match the actual generated image
                    element['width'] = float(width)
                    element['height'] = float(height)
                    
                    # Update points to match new dimensions
                    element['points'] = [[0, 0], [element['width'], element['height']]]
                    
                    aspect_ratio = width / height
                    logger.info(f"📐 Updated placeholder dimensions from {current_width}x{current_height} to {width}x{height} (aspect ratio: {aspect_ratio:.2f})")
                else:
                    logger.warning(f"⚠️ No width/height provided, keeping placeholder dimensions")
                
                placeholder_found = True
                break
        
        if not placeholder_found:
            logger.warning(f"Placeholder element {placeholder_element_id} not found")
            return
        
        # Add new file entry (if not already exists) - do this BEFORE cleanup
        if new_file_id not in files:
            files[new_file_id] = {
                'mimeType': mime_type,
                'id': new_file_id,
                'dataURL': new_file_url,
                'created': int(time.time() * 1000),
            }
            if width and height:
                files[new_file_id]['width'] = width
                files[new_file_id]['height'] = height
        
        # Cleanup: Remove placeholder file entry AFTER updating element and adding new file
        if old_placeholder_file_id and old_placeholder_file_id in files:
            placeholder_file_data = files.get(old_placeholder_file_id)
            # Only remove if it's actually a placeholder file
            if placeholder_file_data and (placeholder_file_data.get('isPlaceholder') or old_placeholder_file_id.startswith('placeholder_')):
                del files[old_placeholder_file_id]
                logger.info(f"🧹 Cleaned up placeholder file: {old_placeholder_file_id}")
            else:
                logger.debug(f"⚠️ Old file ID {old_placeholder_file_id} is not a placeholder, skipping cleanup")
        
        # Also try to find and remove any other placeholder files that might be orphaned
        # (for safety, in case the fileId wasn't stored correctly)
        placeholder_files_to_remove = [
            fid for fid, fdata in files.items() 
            if fdata.get('isPlaceholder') and (fid.startswith('placeholder_') or fdata.get('isNewImage'))
        ]
        for fid in placeholder_files_to_remove:
            # Only remove if it's not referenced by any element
            is_referenced = any(e.get('fileId') == fid for e in elements)
            if not is_referenced:
                del files[fid]
                logger.info(f"🧹 Cleaned up orphaned placeholder file: {fid}")
        
        # Save to database
        await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data))
        logger.info(f"✅ Placeholder updated with image: {new_file_id}")
        
        # Broadcast placeholder update
        updated_element = next((e for e in elements if e.get('id') == placeholder_element_id), None)
        if updated_element:
            await send_to_websocket(session_id, {
                'type': 'image_placeholder_updated',
                'session_id': session_id,
                'canvas_id': canvas_id,
                'element': updated_element,
                'file': files.get(new_file_id, {}),
                'placeholder_element_id': placeholder_element_id,
            })

