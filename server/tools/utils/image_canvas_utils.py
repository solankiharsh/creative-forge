"""
Canvas-related utilities for image generation
Handles canvas operations, locking, and notifications
"""

import asyncio
import base64
import time
import os
import json
import random
import re
from contextlib import asynccontextmanager
from typing import Dict, Any, List, Optional, cast
from services.config_service import FILES_DIR
from services.db_service import db_service
from services.websocket_service import broadcast_session_update, send_to_websocket


def generate_file_id() -> str:
    """Generate unique file ID"""
    from nanoid import generate
    return 'im_' + generate(size=8)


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


async def find_next_best_element_position(canvas_data: Dict[str, Any]) -> tuple[int, int]:
    """Find the next best position for a new element"""
    elements = canvas_data.get("elements", [])
    if not elements:
        return 100, 100

    # Find the rightmost element
    max_x = max((elem.get("x", 0) + elem.get("width", 0)) for elem in elements)
    return max_x + 50, 100


async def generate_new_image_element(
    canvas_id: str,
    fileid: str,
    image_data: Dict[str, Any],
    canvas_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Generate new image element for canvas"""
    if canvas_data is None:
        canvas = await db_service.get_canvas_data(canvas_id)
        if canvas is None:
            canvas = {"data": {}}
        canvas_data = canvas.get("data", {})

    new_x, new_y = await find_next_best_element_position(canvas_data)

    return {
        "type": "image",
        "id": fileid,
        "x": new_x,
        "y": new_y,
        "width": image_data.get("width", 0),
        "height": image_data.get("height", 0),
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
) -> str:
    """Save image to canvas with proper locking and positioning"""
    print(
        f"🖼️ Starting save_image_to_canvas: session_id={session_id}, canvas_id={canvas_id}, filename={filename}"
    )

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

        # Generate a clean file_id without spaces or special characters
        clean_filename = re.sub(r'[^a-zA-Z0-9._-]', '_', filename)
        file_id = clean_filename
        url = f'/api/file/{filename}'  # Keep original filename for URL

        file_data: Dict[str, Any] = {
            'mimeType': mime_type,
            'id': file_id,
            'dataURL': url,
            'created': int(time.time() * 1000),
        }

        print(f"📁 Using clean file_id: {file_id} for filename: {filename}")

        new_image_element: Dict[str, Any] = await generate_new_image_element(
            canvas_id,
            file_id,
            {
                'width': width,
                'height': height,
            },
            canvas_data,
        )

        print(
            f"🎨 Generated image element: id={new_image_element.get('id')}, x={new_image_element.get('x')}, y={new_image_element.get('y')}"
        )

        # Update the canvas data with the new element and file info
        elements_list = cast(List[Dict[str, Any]], canvas_data['elements'])
        elements_list.append(new_image_element)
        canvas_data['files'][file_id] = file_data

        print(
            f"📝 Updated canvas data: elements={len(elements_list)}, files={len(canvas_data['files'])}"
        )

        image_url = f"/api/file/{filename}"

        # Save the updated canvas data back to the database
        await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data))
        print(f"💾 Saved canvas data to database")

        # Broadcast image generation message to frontend
        await broadcast_session_update(
            session_id,
            canvas_id,
            {
                'type': 'image_generated',
                'element': new_image_element,
                'file': file_data,
                'image_url': image_url,
            },
        )
        print(f"📡 Broadcasted image_generated event to frontend")

        return image_url


async def send_image_start_notification(session_id: str, message: str) -> None:
    """Send image generation start notification"""
    await send_to_websocket(
        session_id, {'type': 'image_generation_start', 'message': message}
    )


async def send_image_error_notification(session_id: str, error_message: str) -> None:
    """Send image generation error notification"""
    await send_to_websocket(session_id, {'type': 'error', 'error': error_message})


async def process_image_result(
    image_url: str,
    session_id: str,
    canvas_id: str,
    provider_name: str,
) -> str:
    """Process image generation result and save to canvas"""
    try:
        # Generate a clean filename without spaces or special characters
        clean_provider_name = re.sub(r'[^a-zA-Z0-9._-]', '_', provider_name)
        filename = f"{clean_provider_name}_{int(time.time())}.png"
        file_path = os.path.join(FILES_DIR, filename)
        
        # Handle base64 data URL
        if image_url.startswith("data:image"):
            # Extract base64 data from data URL
            header, base64_data = image_url.split(",", 1)
            
            # Decode and save the image
            image_data = base64.b64decode(base64_data)
            with open(file_path, "wb") as f:
                f.write(image_data)
            
            print(f"✅ Image saved to: {file_path}")
            
            # Save to canvas
            result_url = await save_image_to_canvas(
                session_id=session_id,
                canvas_id=canvas_id,
                filename=filename,
                mime_type="image/png",
                width=1024,  # Default dimensions
                height=1024,
            )
            
            return f"Image generated successfully and added to canvas: {result_url}"
        else:
            # Handle regular URL (download and save)
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get(image_url)
                response.raise_for_status()
                
                with open(file_path, "wb") as f:
                    f.write(response.content)
            
            print(f"✅ Image downloaded and saved to: {file_path}")
            
            # Save to canvas
            result_url = await save_image_to_canvas(
                session_id=session_id,
                canvas_id=canvas_id,
                filename=filename,
                mime_type="image/png",
                width=1024,  # Default dimensions
                height=1024,
            )
            
            return f"Image generated successfully and added to canvas: {result_url}"
        
    except Exception as e:
        await send_image_error_notification(session_id, f"Error processing image result: {str(e)}")
        raise e
