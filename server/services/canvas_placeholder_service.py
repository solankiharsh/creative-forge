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
                original_file_url = storage_service.get_public_url(f"canvases/{original_file_id}")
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


async def update_placeholder_with_image(
    session_id: str,
    canvas_id: str,
    placeholder_element_id: str,
    new_file_id: str,
    new_file_url: str,
    mime_type: str,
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
    """
    logger.info(f"🔄 Updating placeholder {placeholder_element_id} with image {new_file_id}")
    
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
        for element in elements:
            if element.get('id') == placeholder_element_id:
                # Update element to use new file
                element['fileId'] = new_file_id
                element['status'] = 'saved'
                element['customData'] = element.get('customData', {})
                element['customData']['isPlaceholder'] = False
                element['customData']['loadingAnimation'] = False
                element['updated'] = int(time.time() * 1000)
                placeholder_found = True
                break
        
        if not placeholder_found:
            logger.warning(f"Placeholder element {placeholder_element_id} not found")
            return
        
        # Update file data
        if placeholder_file_id := next((fid for fid, fdata in files.items() if fdata.get('isPlaceholder') and fdata.get('originalFileId')), None):
            # Remove placeholder file entry
            del files[placeholder_file_id]
        
        # Add new file entry (if not already exists)
        if new_file_id not in files:
            files[new_file_id] = {
                'mimeType': mime_type,
                'id': new_file_id,
                'dataURL': new_file_url,
                'created': int(time.time() * 1000),
            }
        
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

