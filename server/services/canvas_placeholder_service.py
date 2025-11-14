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
                # Use relative URL instead of localhost (prevents Mixed Content errors)
                original_file_url = f"/api/file/{original_file_id}"
        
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
                element['status'] = 'saved'  # Explicitly set to 'saved' for successful generation
                element['updated'] = int(time.time() * 1000)
                
                # 🔒 FIX: Clean up placeholder structure to match working image elements
                # Remove placeholder-specific fields that might cause issues
                if 'points' in element:
                    del element['points']
                if 'lastCommittedPoint' in element:
                    del element['lastCommittedPoint']
                if 'startBinding' in element:
                    del element['startBinding']
                if 'endBinding' in element:
                    del element['endBinding']
                if 'startArrowhead' in element:
                    del element['startArrowhead']
                if 'endArrowhead' in element:
                    del element['endArrowhead']
                
                # Clean up customData - remove placeholder flags but keep other custom data if needed
                custom_data = element.get('customData', {})
                if custom_data:
                    # Remove placeholder-specific flags
                    custom_data.pop('isPlaceholder', None)
                    custom_data.pop('loadingAnimation', None)
                    # If customData is now empty or only has non-critical fields, we can remove it entirely
                    # to match the working case (which has no customData)
                    if not custom_data or (len(custom_data) == 1 and 'aspectRatio' in custom_data):
                        # Keep aspectRatio if it's the only thing, but we can also remove it to match working case
                        # Actually, let's remove customData entirely to match working case
                        element.pop('customData', None)
                    else:
                        element['customData'] = custom_data
                else:
                    element.pop('customData', None)
                
                # Ensure backgroundColor matches working case (transparent, not #f0f0f0)
                if element.get('backgroundColor') == '#f0f0f0':
                    element['backgroundColor'] = 'transparent'
                
                # Ensure roughness matches working case (0, not 1)
                if element.get('roughness') == 1:
                    element['roughness'] = 0
                
                logger.info(f"✅ Updated element: fileId={element.get('fileId')}, status={element.get('status')}, cleaned placeholder structure")
                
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
            logger.error(f"❌ Placeholder element {placeholder_element_id} not found in canvas. Available element IDs: {[e.get('id') for e in elements[:10]]}")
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
        
        # 🔒 FIX 2: Verify status was saved correctly and fix if needed (fallback)
        # Re-fetch canvas to verify the status was persisted
        try:
            canvas_verify = await db_service.get_canvas_data(canvas_id)
            if canvas_verify:
                canvas_data_verify = canvas_verify.get('data', {})
                elements_verify = canvas_data_verify.get('elements', [])
                updated_element_verify = next((e for e in elements_verify if e.get('id') == placeholder_element_id), None)
                
                if updated_element_verify:
                    current_status = updated_element_verify.get('status')
                    if current_status == 'error':
                        logger.warning(f"⚠️ Status is still 'error' after update! Fixing it now...")
                        # Fix the status
                        updated_element_verify['status'] = 'saved'
                        updated_element_verify['updated'] = int(time.time() * 1000)
                        # Save again with corrected status
                        await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data_verify))
                        logger.info(f"✅ Fixed status from 'error' to 'saved' for element {placeholder_element_id}")
                    elif current_status != 'saved':
                        logger.warning(f"⚠️ Status is '{current_status}' instead of 'saved'. Fixing it now...")
                        updated_element_verify['status'] = 'saved'
                        updated_element_verify['updated'] = int(time.time() * 1000)
                        await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data_verify))
                        logger.info(f"✅ Fixed status from '{current_status}' to 'saved' for element {placeholder_element_id}")
                    else:
                        logger.info(f"✅ Verified status is correctly set to 'saved' for element {placeholder_element_id}")
                else:
                    logger.error(f"❌ Could not find element {placeholder_element_id} after save for verification")
        except Exception as verify_error:
            logger.warning(f"⚠️ Error verifying status after save: {verify_error}")
            # Continue anyway - the update should have worked
        
        # Broadcast placeholder update
        updated_element = next((e for e in elements if e.get('id') == placeholder_element_id), None)
        if updated_element:
            # Ensure status is 'saved' in the broadcast (in case it was modified)
            if updated_element.get('status') != 'saved':
                logger.warning(f"⚠️ Status in element object is '{updated_element.get('status')}', fixing before broadcast")
                updated_element['status'] = 'saved'
            
            await send_to_websocket(session_id, {
                'type': 'image_placeholder_updated',
                'session_id': session_id,
                'canvas_id': canvas_id,
                'element': updated_element,
                'file': files.get(new_file_id, {}),
                'placeholder_element_id': placeholder_element_id,
            })
            logger.info(f"📡 Broadcasted placeholder update with status='saved'")
            
            # 🔒 FIX 3: Additional safeguard - run fix function to catch any edge cases
            try:
                fixed_count = await fix_elements_with_error_status(canvas_id, session_id)
                if fixed_count > 0:
                    logger.info(f"🔧 Fixed {fixed_count} additional element(s) with incorrect status")
            except Exception as fix_error:
                logger.warning(f"⚠️ Error running fix function (non-critical): {fix_error}")


async def fix_elements_with_error_status(
    canvas_id: str,
    session_id: Optional[str] = None,
) -> int:
    """
    🔒 FIX 3: Utility function to fix elements with status='error' that have valid fileIds
    This indicates the image was generated successfully but status wasn't updated correctly.
    
    Args:
        canvas_id: Canvas ID to check
        session_id: Optional session ID for logging
        
    Returns:
        int: Number of elements fixed
    """
    logger.info(f"🔧 Checking canvas {canvas_id} for elements with incorrect status='error'")
    
    fixed_count = 0
    try:
        async with canvas_saving_service.lock_manager.lock_canvas(canvas_id):
            canvas = await db_service.get_canvas_data(canvas_id)
            if canvas is None:
                logger.warning(f"Canvas {canvas_id} not found")
                return 0
            
            canvas_data = canvas.get('data', {})
            if not canvas_data:
                logger.warning(f"Canvas {canvas_id} has no data")
                return 0
                
            elements = canvas_data.get('elements', [])
            files = canvas_data.get('files', {})
            
            # Create a copy of elements to modify
            fixed_elements = []
            modified = False
            
            # Find elements with status='error' that have valid fileIds
            for element in elements:
                if element.get('status') == 'error':
                    file_id = element.get('fileId')
                    if file_id and file_id in files:
                        # Element has valid fileId and file exists - this is a successful generation
                        # Status should be 'saved', not 'error'
                        element_id = element.get('id')
                        logger.warning(f"⚠️ Found element {element_id} with status='error' but valid fileId={file_id}. Fixing...")
                        
                        # Create a fixed copy of the element
                        fixed_element = dict(element)  # Make a copy
                        
                        # Fix status
                        fixed_element['status'] = 'saved'
                        fixed_element['updated'] = int(time.time() * 1000)
                        
                        # 🔒 Clean up placeholder structure to match working image elements
                        # Remove placeholder-specific fields
                        fixed_element.pop('points', None)
                        fixed_element.pop('lastCommittedPoint', None)
                        fixed_element.pop('startBinding', None)
                        fixed_element.pop('endBinding', None)
                        fixed_element.pop('startArrowhead', None)
                        fixed_element.pop('endArrowhead', None)
                        
                        # Clean up customData - remove it entirely to match working case
                        fixed_element.pop('customData', None)
                        
                        # Ensure backgroundColor matches working case (transparent, not #f0f0f0)
                        if fixed_element.get('backgroundColor') == '#f0f0f0':
                            fixed_element['backgroundColor'] = 'transparent'
                        
                        # Ensure roughness matches working case (0, not 1)
                        if fixed_element.get('roughness') == 1:
                            fixed_element['roughness'] = 0
                        
                        fixed_elements.append(fixed_element)
                        fixed_count += 1
                        modified = True
                        logger.info(f"✅ Fixed element {element_id}: status='error' -> 'saved', cleaned placeholder structure")
                    else:
                        # Keep element as-is if fileId is invalid
                        fixed_elements.append(element)
                else:
                    # Keep element as-is if status is not 'error'
                    fixed_elements.append(element)
            
            if modified and fixed_count > 0:
                # Update canvas_data with fixed elements
                canvas_data['elements'] = fixed_elements
                
                # Save the fixed canvas data
                logger.info(f"💾 Saving fixed canvas data with {fixed_count} fixed elements...")
                await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data))
                logger.info(f"✅ Fixed {fixed_count} element(s) with incorrect status in canvas {canvas_id}")
                
                # Verify the save worked
                try:
                    canvas_verify = await db_service.get_canvas_data(canvas_id)
                    if canvas_verify:
                        elements_verify = canvas_verify.get('data', {}).get('elements', [])
                        error_count = sum(1 for el in elements_verify if el.get('status') == 'error')
                        if error_count == 0:
                            logger.info(f"✅ Verified: No elements with 'error' status remaining")
                        else:
                            logger.warning(f"⚠️ Warning: {error_count} elements still have 'error' status after save")
                except Exception as verify_error:
                    logger.warning(f"⚠️ Could not verify save: {verify_error}")
            else:
                logger.info(f"✅ No elements with incorrect status found in canvas {canvas_id}")
                
    except Exception as e:
        logger.error(f"❌ Error fixing elements with error status: {e}")
        logger.exception("Full traceback:")
    
    return fixed_count

