"""
Video canvas utilities module
Contains functions for video processing, canvas operations, and notifications
"""

import json
import time
import os
import asyncio
from contextlib import asynccontextmanager
from typing import Dict, List, Any, Tuple, Optional, Union
from services.config_service import FILES_DIR
from services.db_service import db_service
from services.websocket_service import send_to_websocket, broadcast_session_update  # type: ignore
from services.storage_service import storage_service
from services.canvas_saving_service import canvas_saving_service, MediaType
from common import DEFAULT_PORT
from utils.http_client import HttpClient
import aiofiles
import mimetypes
from pymediainfo import MediaInfo
from nanoid import generate
import random
from utils.canvas import find_next_best_element_position
from utils.logger_config import logger
from tools.utils.image_canvas_utils import extract_frame_metadata, calculate_fitted_dimensions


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


async def save_video_to_canvas(
    session_id: str,
    canvas_id: str,
    video_url: str,
    frame_metadata: Optional[Dict[str, Any]] = None
) -> Tuple[str, Dict[str, Any], Dict[str, Any]]:
    """
    Download video, save to files, create canvas element and return data

    Args:
        session_id: Session ID for notifications
        canvas_id: Canvas ID to add video element
        video_url: URL to download video from
        frame_metadata: Optional frame metadata for positioning within a frame

    Returns:
        Tuple of (filename, file_data, new_video_element)
    """
    # Use the new unified service
    final_url = await canvas_saving_service.save_media_to_canvas(
        session_id=session_id,
        canvas_id=canvas_id,
        media_source=video_url,
        media_type=MediaType.VIDEO,
        frame_metadata=frame_metadata
    )
    
    # Extract filename from URL for backward compatibility
    filename = final_url.split('/')[-1]
    
    # Create file data for backward compatibility
    file_id = f"video_{int(time.time() * 1000)}"
    file_data = {
        "mimeType": "video/mp4",
        "id": file_id,
        "dataURL": final_url,
        "created": int(time.time() * 1000),
    }
    
    # Create element data for backward compatibility
    new_video_element = {
        "id": f"video_{file_id}",
        "type": "embeddable",
        "link": final_url,
        "x": 0,
        "y": 0,
        "width": 320,
        "height": 180,
        "angle": 0,
        "strokeColor": "#000000",
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 1,
        "strokeStyle": "solid",
        "roughness": 1,
        "opacity": 100,
        "groupIds": [],
        "frameId": frame_metadata.get('frame_id') if frame_metadata else None,
        "roundness": None,
        "seed": int(time.time() * 1000) % 1000000,
        "versionNonce": int(time.time() * 1000) % 1000000,
        "isDeleted": False,
        "updated": int(time.time() * 1000),
        "status": "saved",
        "points": [[0, 0], [320, 180]],
        "lastCommittedPoint": None,
        "startBinding": None,
        "endBinding": None,
        "startArrowhead": None,
        "endArrowhead": None,
        "boundElements": None,
        "customData": None,
    }
    
    return filename, file_data, new_video_element


async def send_video_start_notification(session_id: str, message: str) -> None:
    """Send WebSocket notification about video generation start"""
    await send_to_websocket(session_id, {
        "type": "video_generation_started",
        "message": message
    })


async def send_video_completion_notification(
    session_id: str,
    canvas_id: str,
    filename: str,
    video_url: str,
    file_data: Dict[str, Any],
    new_video_element: Dict[str, Any]
) -> None:
    """Send WebSocket notification about video generation completion"""
    await broadcast_session_update(session_id, canvas_id, {
        'type': 'video_generated',
        'session_id': session_id,
        'canvas_id': canvas_id,
        'element': new_video_element,
        'file': file_data,
        'video_url': video_url,
    })


async def send_video_error_notification(session_id: str, error_message: str) -> None:
    """Send WebSocket notification about video generation error"""
    await send_to_websocket(session_id, {
        "type": "video_generation_error",
        "error": error_message
    })


def format_video_success_message(filename: str, video_url: Optional[str] = None) -> str:
    """Format success message for video generation"""
    if video_url:
        return f"Video generated successfully! [video_id: {filename}]({video_url})"
    else:
        return f"Video generated successfully! [video_id: {filename}]"


async def process_video_result(
    session_id: str,
    canvas_id: str,
    video_url: str,
    frame_metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Process video result and save to canvas
    
    Args:
        session_id: Session ID for notifications
        canvas_id: Canvas ID to save video to
        video_url: URL of the generated video
        frame_metadata: Optional frame metadata for positioning
        
    Returns:
        str: Success message with video URL
    """
    try:
        # Save video to canvas and get file info
        filename, file_data, new_video_element = await save_video_to_canvas(
            session_id=session_id,
            canvas_id=canvas_id,
            video_url=video_url,
            frame_metadata=frame_metadata
        )

        # Send completion notification
        await send_video_completion_notification(
            session_id=session_id,
            canvas_id=canvas_id,
            filename=filename,
            video_url=video_url,
            file_data=file_data,
            new_video_element=new_video_element
        )

        # Format success message
        success_message = format_video_success_message(filename, video_url)
        logger.info(f"✅ Video processing completed: {filename}")
        
        return success_message

    except Exception as e:
        error_msg = f"Failed to process video result: {str(e)}"
        logger.error(f"❌ {error_msg}")
        
        # Send error notification
        await send_video_error_notification(session_id, error_msg)
        
        raise Exception(error_msg)


def generate_video_file_id() -> str:
    """Generate unique video file ID"""
    return f"vi_{generate()}"


async def get_video_info_and_save(
    video_url: str, 
    output_path: str
) -> Tuple[str, int, int, str]:
    """
    Download video and extract metadata
    
    Args:
        video_url: URL to download video from
        output_path: Path to save video (without extension)
        
    Returns:
        Tuple of (mime_type, width, height, extension)
    """
    try:
        # Download video
        async with HttpClient.create_aiohttp() as session:
            async with session.get(video_url) as response:
                if response.status != 200:
                    raise Exception(f"Failed to download video: HTTP {response.status}")
                
                video_data = await response.read()
        
        # Determine file extension from content type
        content_type = response.headers.get('content-type', 'video/mp4')
        if 'webm' in content_type:
            extension = 'webm'
        elif 'ogg' in content_type:
            extension = 'ogg'
        else:
            extension = 'mp4'
        
        # Save video file
        video_path = f"{output_path}.{extension}"
        async with aiofiles.open(video_path, 'wb') as f:
            await f.write(video_data)
        
        # Extract metadata using MediaInfo
        media_info = MediaInfo.parse(video_path)
        video_track = media_info.video_tracks[0] if media_info.video_tracks else None
        
        if video_track:
            width = video_track.width or 320
            height = video_track.height or 180
        else:
            width, height = 320, 180
        
        logger.info(f"🎥 Video saved: {video_path} ({width}x{height})")
        
        return content_type, width, height, extension
        
    except Exception as e:
        logger.error(f"❌ Failed to process video: {e}")
        raise


async def generate_new_video_element(
    canvas_id: str,
    file_id: str,
    dimensions: Dict[str, int],
    canvas_data: Optional[Dict[str, Any]] = None,
    frame_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Generate a new video element for the canvas
    
    Args:
        canvas_id: Canvas ID
        file_id: Unique file identifier
        dimensions: Video dimensions (width, height)
        canvas_data: Current canvas data (optional)
        frame_metadata: Optional frame positioning metadata
        
    Returns:
        Dict containing the video element data
    """
    # Calculate position
    if frame_metadata and 'frame_id' in frame_metadata:
        # Position within frame
        x = frame_metadata.get('x', 0)
        y = frame_metadata.get('y', 0)
    else:
        # Calculate position to avoid overlaps
        if canvas_data and 'elements' in canvas_data:
            x, y = find_next_best_element_position(
                canvas_data['elements'], 
                dimensions['width'], 
                dimensions['height']
            )
        else:
            x, y = 0, 0
    
    # Generate unique element ID
    element_id = f"video_{file_id}_{int(time.time() * 1000)}"
    
    # Create video element
    video_element = {
        "id": element_id,
        "type": "embeddable",
        "x": x,
        "y": y,
        "width": float(dimensions['width']),
        "height": float(dimensions['height']),
        "angle": 0,
        "strokeColor": "#000000",
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 1,
        "strokeStyle": "solid",
        "roughness": 1,
        "opacity": 100,
        "groupIds": [],
        "frameId": frame_metadata.get('frame_id') if frame_metadata else None,
        "roundness": None,
        "seed": int(time.time() * 1000) % 1000000,
        "versionNonce": int(time.time() * 1000) % 1000000,
        "isDeleted": False,
        "updated": int(time.time() * 1000),
        "status": "saved",
        "points": [[0, 0], [float(dimensions['width']), float(dimensions['height'])]],
        "lastCommittedPoint": None,
        "startBinding": None,
        "endBinding": None,
        "startArrowhead": None,
        "endArrowhead": None,
        "boundElements": None,
        "customData": None,
        "link": None,  # Will be set later in save_video_to_canvas
        "locked": False,
        "scale": [1, 1],
    }
    
    return video_element
