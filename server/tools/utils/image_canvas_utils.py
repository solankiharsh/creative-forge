"""
Canvas-related utilities for image generation
Handles canvas operations, locking, and notifications
"""

import asyncio
import random
import time
import json
import re
from contextlib import asynccontextmanager
from typing import Dict, List, Any, Optional, Union, cast, Tuple
from nanoid import generate
from services.db_service import db_service
from services.websocket_service import broadcast_session_update
from services.websocket_service import send_to_websocket
from utils.canvas import find_next_best_element_position
from utils.logger_config import logger
from utils.url_utils import is_cdn_url, is_localhost_url, is_supabase_url, validate_and_force_supabase_url


def generate_file_id() -> str:
    """Generate unique file ID"""
    return 'im_' + generate(size=8)


def extract_frame_metadata(prompt: str) -> Optional[Dict[str, Any]]:
    """
    Extract frame generation metadata from prompt
    
    Args:
        prompt: The prompt text that may contain frame metadata
        
    Returns:
        Dictionary with frame metadata if found, None otherwise
    """
    # Look for <frame_generation> tag
    frame_match = re.search(
        r'<frame_generation>(.*?)</frame_generation>',
        prompt,
        re.DOTALL
    )
    
    if not frame_match:
        return None
        
    frame_content = frame_match.group(1)
    
    # Extract individual fields
    frame_data = {}
    
    patterns = {
        'frame_id': r'<frame_id>(.*?)</frame_id>',
        'frame_x': r'<frame_x>(.*?)</frame_x>',
        'frame_y': r'<frame_y>(.*?)</frame_y>',
        'frame_width': r'<frame_width>(.*?)</frame_width>',
        'frame_height': r'<frame_height>(.*?)</frame_height>',
    }
    
    for key, pattern in patterns.items():
        match = re.search(pattern, frame_content)
        if match:
            try:
                # Try to convert to float for numeric values
                value = match.group(1)
                frame_data[key] = float(value) if key != 'frame_id' else value
            except ValueError:
                frame_data[key] = match.group(1)
                
    # Only return if we have all required fields
    required_fields = ['frame_id', 'frame_x', 'frame_y', 'frame_width', 'frame_height']
    if all(field in frame_data for field in required_fields):
        return frame_data
        
    return None


def calculate_fitted_dimensions(
    content_width: int,
    content_height: int,
    frame_width: float,
    frame_height: float
) -> Tuple[float, float]:
    """
    Calculate dimensions to fit content inside frame while maintaining aspect ratio
    
    Args:
        content_width: Original content width
        content_height: Original content height
        frame_width: Frame width
        frame_height: Frame height
        
    Returns:
        Tuple of (fitted_width, fitted_height)
    """
    # Calculate aspect ratios
    content_aspect = content_width / content_height if content_height > 0 else 1
    frame_aspect = frame_width / frame_height if frame_height > 0 else 1
    
    # Fit content to frame
    if content_aspect > frame_aspect:
        # Content is wider - fit to frame width
        fitted_width = frame_width
        fitted_height = frame_width / content_aspect
    else:
        # Content is taller - fit to frame height
        fitted_height = frame_height
        fitted_width = frame_height * content_aspect
        
    return fitted_width, fitted_height


class CanvasLockManager:
    """Canvas lock manager to prevent concurrent operations causing position overlap"""

    def __init__(self) -> None:
        self._locks: Dict[str, asyncio.Lock] = {}

    @asynccontextmanager
    async def lock_canvas(self, canvas_id: str):
        if canvas_id not in self._locks:
            self._locks[canvas_id] = asyncio.Lock()

        async with self._locks[canvas_id]:
            yield


# Global lock manager instance
canvas_lock_manager = CanvasLockManager()


async def generate_new_image_element(
    canvas_id: str,
    fileid: str,
    image_data: Dict[str, Any],
    canvas_data: Optional[Dict[str, Any]] = None,
    frame_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Generate new image element for canvas
    
    Args:
        canvas_id: Canvas ID
        fileid: File ID
        image_data: Image data with width and height
        canvas_data: Canvas data (optional, will be fetched if not provided)
        frame_metadata: Frame metadata for positioning (optional)
    """
    if canvas_data is None:
        canvas = await db_service.get_canvas_data(canvas_id)
        if canvas is None:
            canvas = {"data": {}}
        canvas_data = canvas.get("data", {})

    # Determine position and dimensions
    if frame_metadata:
        # Use frame position and fit content to frame
        new_x = frame_metadata['frame_x']
        new_y = frame_metadata['frame_y']
        
        # Calculate fitted dimensions
        content_width = image_data.get("width", 0)
        content_height = image_data.get("height", 0)
        frame_width = frame_metadata['frame_width']
        frame_height = frame_metadata['frame_height']
        
        fitted_width, fitted_height = calculate_fitted_dimensions(
            content_width, content_height, frame_width, frame_height
        )
        
        # Center the content within the frame
        new_x += (frame_width - fitted_width) / 2
        new_y += (frame_height - fitted_height) / 2
        
        final_width = fitted_width
        final_height = fitted_height
        
        print(f"📐 Frame positioning: x={new_x}, y={new_y}, w={final_width}, h={final_height}")
    else:
        # Auto-position
        new_x, new_y = await find_next_best_element_position(canvas_data)
        final_width = image_data.get("width", 0)
        final_height = image_data.get("height", 0)

    return {
        "type": "image",
        "id": fileid,
        "x": new_x,
        "y": new_y,
        "width": final_width,
        "height": final_height,
        "angle": 0,
        "fileId": fileid,
        "strokeColor": "#000000",
        "fillStyle": "solid",
        "strokeStyle": "solid",
        "boundElements": None,
        "roundness": None,
        "frameId": None,
        "backgroundColor": "transparent",
        "strokeWidth": 1,
        "roughness": 0,
        "opacity": 100,
        "groupIds": [],
        "seed": int(random.random() * 1000000),
        "version": 1,
        "versionNonce": int(random.random() * 1000000),
        "isDeleted": False,
        "index": None,
        "updated": 0,
        "link": None,
        "locked": False,
        "status": "saved",
        "scale": [1, 1],
        "crop": None,
    }


async def save_image_to_canvas(
    session_id: str,
    canvas_id: str,
    filename: str,
    mime_type: str,
    width: int,
    height: int,
    frame_metadata: Optional[Dict[str, Any]] = None,
    image_url: Optional[str] = None,  # Optional: Pre-uploaded Supabase URL to use
) -> str:
    """Save image to canvas with proper locking and positioning
    
    Args:
        session_id: Session ID
        canvas_id: Canvas ID
        filename: Image filename
        mime_type: Image MIME type
        width: Image width
        height: Image height
        frame_metadata: Optional frame metadata for positioning within a frame
    """
    print(
        f"🖼️ Starting save_image_to_canvas: session_id={session_id}, canvas_id={canvas_id}, filename={filename}"
    )

    # Check if this canvas is associated with a template
    canvas_metadata = await db_service.get_canvas_metadata(canvas_id)
    template_metadata = canvas_metadata.get('template_metadata') if canvas_metadata else None

    # Use lock to ensure atomicity of the save process
    async with canvas_lock_manager.lock_canvas(canvas_id):
        # Fetch canvas data once inside the lock
        canvas: Optional[Dict[str, Any]] = await db_service.get_canvas_data(canvas_id)
        if canvas is None:
            canvas = {'data': {}}
        canvas_data: Dict[str, Any] = canvas.get('data', {})

        print(
            f"📊 Canvas data loaded: elements={len(canvas_data.get('elements', []))}, files={len(canvas_data.get('files', {}))}"
        )

        # Ensure 'elements' and 'files' keys exist
        if 'elements' not in canvas_data:
            canvas_data['elements'] = []
        if 'files' not in canvas_data:
            canvas_data['files'] = {}

        # Use filename as file_id for Excalidraw compatibility
        file_id = filename  # This ensures fileId matches the actual filename
        
        # 🎯 Use provided URL if available (should be Supabase URL from upload)
        from services.storage_service import storage_service
        import os
        url = None
        
        # ✅ FIX: Validate image_url - reject CDN URLs, only accept Supabase URLs
        if image_url:
            # Reject CDN URLs and localhost URLs
            if is_cdn_url(image_url) or is_localhost_url(image_url):
                logger.warning(f"⚠️ Rejecting invalid URL, will upload to Supabase: {image_url[:100]}...")
                image_url = None  # Force upload to Supabase
            # Accept Supabase URLs
            elif is_supabase_url(image_url):
                url = image_url
                logger.info(f"✅ Using provided Supabase URL: {url[:100]}...")
            else:
                # Unknown URL format, will check/upload
                image_url = None
        
        if not url:
            # No valid URL provided, need to upload/get URL
            # First, check if file exists in Supabase Storage (most reliable)
            try:
                file_exists = await storage_service.file_exists(f"canvases/{filename}")
                if file_exists:
                    url = await storage_service.get_public_url(f"canvases/{filename}")
                    # Verify it's actually a Supabase URL, not a localhost fallback
                    if url and isinstance(url, str) and (url.startswith('http://localhost') or url.startswith('http://127.0.0.1')):
                        # get_public_url returned a localhost fallback, so file doesn't actually exist in Supabase
                        logger.warning(f"⚠️ File not actually in Supabase Storage (got localhost fallback), will upload")
                        url = None
                    else:
                        logger.info(f"✅ File exists in Supabase Storage: {url[:100]}...")
            except Exception as e:
                logger.warning(f"⚠️ Error checking Supabase Storage: {e}")
            
            # If file not in Supabase, try to upload it now
            if not url:
                try:
                    from services.config_service import FILES_DIR
                    file_path = os.path.join(FILES_DIR, filename)
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as f:
                            file_data_bytes = f.read()
                        
                        # Upload to Supabase Storage
                        url = await storage_service.upload_file(
                            file_path=filename,
                            file_data=file_data_bytes,
                            content_type=mime_type,
                            directory='canvases'
                        )
                        logger.info(f"✅ Uploaded to Supabase Storage: {url[:100]}...")
                    else:
                        logger.warning(f"⚠️ Local file not found: {file_path}")
                except Exception as upload_error:
                    logger.warning(f"⚠️ Upload to Supabase failed: {upload_error}")
            
            # ✅ FIX: Validate and force Supabase URL using utility function
            if url:
                url = validate_and_force_supabase_url(
                    url,
                    filename,
                    storage_service,
                    fallback_to_relative=False
                )
            
            # Last resort: use relative URL (never localhost absolute URL)
            if not url:
                # Use relative URL instead of localhost absolute URL
                url = f"/api/file/{filename}"
                logger.warning(f"⚠️ Using relative URL as last resort: {url}")
        
        if not url:
            raise Exception(f"Failed to get URL for {filename}")

        file_data: Dict[str, Any] = {
            'mimeType': mime_type,
            'id': file_id,
            'dataURL': url,
            'created': int(time.time() * 1000),
        }

        print(f"📁 Using filename as file_id: {file_id}")

        new_image_element: Dict[str, Any] = await generate_new_image_element(
            canvas_id,
            file_id,
            {
                'width': width,
                'height': height,
            },
            canvas_data,
            frame_metadata,
        )

        print(
            f"🎨 Generated image element: id={new_image_element.get('id')}, "
            f"x={new_image_element.get('x')}, y={new_image_element.get('y')}, "
            f"width={new_image_element.get('width')}, height={new_image_element.get('height')}, "
            f"fileId={new_image_element.get('fileId')}"
        )

        # Update the canvas data with the new element and file info
        elements_list = cast(List[Dict[str, Any]], canvas_data['elements'])
        elements_list.append(new_image_element)
        canvas_data['files'][file_id] = file_data

        print(
            f"📝 Updated canvas data: elements={len(elements_list)}, files={len(canvas_data['files'])}"
        )
        print(f"   New element added to position ({new_image_element.get('x')}, {new_image_element.get('y')})")

        # Use Supabase URL for the broadcast message
        image_url = url  # This is already the Supabase URL

        # Save the updated canvas data back to the database
        await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data))
        print(f"💾 Saved canvas data to database")

        # Broadcast image generation message to frontend
        broadcast_payload = {
            'type': 'image_generated',
            'element': new_image_element,
            'file': file_data,
            'image_url': image_url,
            'canvas_id': canvas_id,  # Ensure canvas_id is included
            'session_id': session_id,  # Ensure session_id is included
        }
        print(f"📡 Broadcasting image_generated event:")
        print(f"   session_id: {session_id}")
        print(f"   canvas_id: {canvas_id}")
        print(f"   element_id: {new_image_element.get('id')}")
        print(f"   element_position: ({new_image_element.get('x')}, {new_image_element.get('y')})")
        print(f"   file_id: {file_id}")
        print(f"   image_url: {image_url[:100]}...")
        
        try:
            await broadcast_session_update(
                session_id,
                canvas_id,
                broadcast_payload,
            )
            print(f"✅ Image_generated event broadcasted successfully")
        except Exception as e:
            print(f"❌ Failed to broadcast image_generated event: {e}")
            import traceback
            traceback.print_exc()

        # If this canvas is from a template, save to template_assets table
        if template_metadata:
            try:
                from services.config_service import FILES_DIR
                from nanoid import generate as nanoid_generate
                
                asset_id = nanoid_generate()
                template_id = template_metadata.get('template_id')
                template_name = template_metadata.get('template_name', '')
                original_prompt = template_metadata.get('original_prompt', '')
                final_prompt = template_metadata.get('final_prompt', '')
                
                # Get provider and model from metadata if available
                provider = template_metadata.get('provider', 'unknown')
                model = template_metadata.get('model', 'unknown')
                
                # Construct full file path
                import os
                file_path = os.path.join(FILES_DIR, filename)
                
                await db_service.save_template_asset(
                    asset_id=asset_id,
                    template_id=template_id,
                    template_name=template_name,
                    file_path=filename,  # Store just filename (without canvases/ prefix) - the UI will add it when needed
                    original_prompt=original_prompt,
                    final_prompt=final_prompt,
                    model=model,
                    provider=provider,
                    canvas_id=canvas_id,
                    session_id=session_id,
                    file_type='image',
                    thumbnail_path=None,
                    width=width,
                    height=height
                )
                print(f"✅ Saved template asset: {asset_id} for template {template_id}")
            except Exception as e:
                print(f"⚠️  Failed to save template asset: {e}")
                # Don't fail the whole operation if template asset saving fails

        return image_url


async def send_image_start_notification(session_id: str, message: str) -> None:
    """Send image generation start notification"""
    await send_to_websocket(
        session_id, {'type': 'image_generation_start', 'message': message}
    )


async def send_image_error_notification(session_id: str, error_message: str) -> None:
    """Send image generation error notification"""
    await send_to_websocket(session_id, {'type': 'error', 'error': error_message})
