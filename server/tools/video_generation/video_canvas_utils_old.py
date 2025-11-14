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
from utils.url_utils import is_cdn_url, is_localhost_url, validate_and_force_supabase_url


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
        # Generate unique video ID
        video_id = generate_video_file_id()

        # Download and save video
        logger.info(f"🎥 Downloading video from: {video_url}")
        try:
            mime_type, width, height, extension = await get_video_info_and_save(
                video_url, os.path.join(FILES_DIR, f"{video_id}")
            )
            filename = f"{video_id}.{extension}"
            logger.info(f"🎥 Video saved as: {filename}, dimensions: {width}x{height}")
        except Exception as e:
            logger.error(f"❌ Failed to download video from {video_url}: {e}")
            raise Exception(f"Video download failed: {e}")

        # Upload to Supabase Storage (similar to image upload)
        storage_url = None
        supabase_available = False
        
        try:
            # Read file content for Supabase upload
            file_path = os.path.join(FILES_DIR, filename)
            logger.info(f"🎥 Reading video file from: {file_path}")
            
            if not os.path.exists(file_path):
                raise Exception(f"Video file not found at {file_path}")
            
            with open(file_path, 'rb') as f:
                file_data_bytes = f.read()
            
            logger.info(f"🎥 Video file size: {len(file_data_bytes)} bytes")
            
            # Check if storage service is available
            if not hasattr(storage_service, 'supabase_url') or not storage_service.supabase_url:
                raise Exception("Supabase Storage service not properly initialized - missing VITE_SUPABASE_URL")
            
            if not hasattr(storage_service, 'supabase_key') or not storage_service.supabase_key:
                raise Exception("Supabase Storage service not properly initialized - missing SUPABASE_SERVICE_ROLE_KEY or VITE_SUPABASE_ANON_KEY")
            
            logger.info(f"🎥 Uploading video to Supabase Storage: {filename}")
            
            # Upload to Supabase Storage with directory structure
            # Use application/octet-stream for video files as Supabase doesn't support video/mp4
            storage_url = await storage_service.upload_file(
                filename,
                file_data_bytes,
                content_type="application/octet-stream",  # Force compatible MIME type
                directory="canvases"  # Organized in canvases/ directory
            )
            supabase_available = True
            logger.info(f"✅ PRIMARY: Uploaded video to Supabase Storage: {storage_url}")
        except Exception as e:
            logger.error(f"❌ Supabase Storage upload failed for video {filename}: {e}")
            import traceback
            logger.error(f"❌ Full traceback: {traceback.format_exc()}")
            # Fallback to local storage (only works in development)
        
        # Build response - prioritize Supabase URL
        if supabase_available and storage_url:
            # ✅ Supabase Storage (PRIMARY) - globally accessible
            primary_url = storage_url
            logger.debug(f"📦 Using Supabase Storage URL for video (globally accessible)")
        else:
            # ⚠️ Local Storage (FALLBACK) - only works in development
            # Use relative URL instead of localhost (prevents Mixed Content errors)
            primary_url = f'/api/file/{filename}'
            logger.debug(f"📁 Using local storage for video (development mode)")

        # Create file data
        file_id = generate_video_file_id()
        file_data: Dict[str, Any] = {
            "mimeType": mime_type,
            "id": file_id,
            "dataURL": primary_url,  # Use Supabase URL if available, local as fallback
            "created": int(time.time() * 1000),
        }

        # Create new video element for canvas
        new_video_element: Dict[str, Any] = await generate_new_video_element(
            canvas_id,
            file_id,
            {
                "width": width,
                "height": height,
            },
            None,  # canvas_data will be fetched inside generate_new_video_element
            frame_metadata,
        )

        # Update canvas data
        canvas_data: Optional[Dict[str, Any]] = await db_service.get_canvas_data(canvas_id)
        if canvas_data is None:
            canvas_data = {}
        if "data" not in canvas_data:
            canvas_data["data"] = {}
        if "elements" not in canvas_data["data"]:
            canvas_data["data"]["elements"] = []
        if "files" not in canvas_data["data"]:
            canvas_data["data"]["files"] = {}

        # Update video element link before saving to canvas
        new_video_element["link"] = primary_url

        canvas_data["data"]["elements"].append(
            new_video_element)  # type: ignore
        canvas_data["data"]["files"][file_id] = file_data

        # Save updated canvas data
        await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data["data"]))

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
    new_video_element: Dict[str, Any],
    file_data: Dict[str, Any],
    video_url: str
) -> None:
    """Send WebSocket notification about video generation completion"""
    await broadcast_session_update(
        session_id,
        canvas_id,
        {
            "type": "video_generated",
            "session_id": session_id,
            "canvas_id": canvas_id,
            "element": new_video_element,
            "file": file_data,
            "video_url": video_url,
        },
    )


async def send_video_error_notification(session_id: str, error_message: str) -> None:
    """Send WebSocket notification about video generation error"""
    logger.error(f"🎥 Video generation error: {error_message}")
    await send_to_websocket(session_id, {
        "type": "error",
        "error": error_message
    })


def format_video_success_message(filename: str, video_url: Optional[str] = None) -> str:
    """Format success message for video generation
    
    Args:
        filename: Video filename
        video_url: Actual video URL (Supabase or local). If provided, use it directly.
    """
    # ✅ FIX: Validate video_url - reject CDN URLs using utility function
    if video_url:
        # Validate and force Supabase URL (can't await in sync function, so construct directly)
        if is_cdn_url(video_url) or is_localhost_url(video_url):
            video_url = validate_and_force_supabase_url(
                video_url,
                filename,
                storage_service,
                fallback_to_relative=False
            )
        
        return f"video generated successfully ![video_id: {filename}]({video_url})"
    
    # ✅ FIX: Construct Supabase URL directly (can't await in sync function)
    # Note: This is a sync function, so we construct the URL directly
    # The actual file existence check happens when the URL is accessed
    try:
        storage_url = f"{storage_service.storage_url}/object/public/{storage_service.bucket_name}/canvases/{filename}"
        logger.debug(f"✅ Constructed Supabase URL for video: {storage_url[:100]}...")
        return f"video generated successfully ![video_id: {filename}]({storage_url})"
    except Exception as e:
        logger.warning(f"⚠️ Error constructing Supabase URL: {e}")
        # Last resort: relative URL
        return f"video generated successfully ![video_id: {filename}](/api/file/{filename})"


async def process_video_result(
    video_url: str,
    session_id: str,
    canvas_id: str,
    provider_name: str = "",
    frame_metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Complete video processing pipeline: save, update canvas, notify

    Args:
        video_url: URL of the generated video
        session_id: Session ID for notifications
        canvas_id: Canvas ID to add video element
        provider_name: Name of the provider (for logging)
        frame_metadata: Optional frame metadata for positioning within a frame

    Returns:
        Success message with video link
    """
    try:
        # Save video to canvas and get file info
        filename, file_data, new_video_element = await save_video_to_canvas(
            session_id=session_id,
            canvas_id=canvas_id,
            video_url=video_url,
            frame_metadata=frame_metadata
        )

        # Get the actual video URL (Supabase or local)
        actual_video_url = file_data["dataURL"]
        
        # Update the video element's link property to the actual URL
        new_video_element["link"] = actual_video_url
        
        # Send completion notification
        await send_video_completion_notification(
            session_id=session_id,
            canvas_id=canvas_id,
            new_video_element=new_video_element,
            file_data=file_data,
            video_url=actual_video_url
        )

        provider_info = f" using {provider_name}" if provider_name else ""
        logger.success(f"🎥 Video generation completed{provider_info}: {filename}")
        return format_video_success_message(filename, actual_video_url)

    except Exception as e:
        error_message = str(e)
        await send_video_error_notification(session_id, error_message)
        raise e


def generate_video_file_id() -> str:
    return "vi_" + generate(size=8)


async def get_video_info_and_save(
    url: str, file_path_without_extension: str
) -> Tuple[str, int, int, str]:
    # Check if this is a local file path or a URL
    if os.path.exists(url):
        # It's a local file path - just copy it
        logger.info(f"🎥 Video is already a local file: {url}")
        temp_path = f"{file_path_without_extension}.mp4"
        
        # Copy the file
        import shutil
        shutil.copy2(url, temp_path)
        logger.debug(f"🎥 Video copied to {temp_path}")
        
        # Clean up the original temp file if it's in a temp directory
        if "/tmp/" in url or "/var/folders/" in url:
            try:
                os.remove(url)
                logger.debug(f"🎥 Cleaned up temp file: {url}")
            except Exception as e:
                logger.warning(f"Failed to delete temp file {url}: {e}")
    else:
        # Fetch the video asynchronously from URL
        async with HttpClient.create_aiohttp() as session:
            async with session.get(url) as response:
                video_content = await response.read()

        # Save to temporary mp4 file first
        temp_path = f"{file_path_without_extension}.mp4"
        async with aiofiles.open(temp_path, "wb") as out_file:
            await out_file.write(video_content)
        logger.debug(f"🎥 Video saved to {temp_path}")

    try:
        media_info = MediaInfo.parse(temp_path)  # type: ignore
        width: int = 0
        height: int = 0

        for track in media_info.tracks:  # type: ignore
            if track.track_type == "Video":  # type: ignore
                width = int(track.width or 0)  # type: ignore
                height = int(track.height or 0)  # type: ignore
                logger.debug(f"Width: {width}, Height: {height}")
                break

        extension = "mp4"  # Default to mp4, can be flexible based on codec_name

        # Get mime type - use application/octet-stream for Supabase compatibility
        mime_type = "application/octet-stream"  # Supabase doesn't support video/mp4

        logger.debug(
            f"🎥 Video info - width: {width}, height: {height}, mime_type: {mime_type}, extension: {extension}"
        )

        return mime_type, width, height, extension
    except Exception as e:
        logger.error(f"Error probing video file {temp_path}: {str(e)}")
        raise e


async def generate_new_video_element(
    canvas_id: str,
    fileid: str,
    video_data: Dict[str, Any],
    canvas_data: Optional[Dict[str, Any]] = None,
    frame_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Generate new video element for canvas
    
    Args:
        canvas_id: Canvas ID
        fileid: File ID
        video_data: Video data with width and height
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
        content_width = video_data.get("width", 0)
        content_height = video_data.get("height", 0)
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
        
        logger.info(f"📐 Frame positioning for video: x={new_x}, y={new_y}, w={final_width}, h={final_height}")
    else:
        # Auto-position
        new_x, new_y = await find_next_best_element_position(canvas_data)
        final_width = video_data.get("width", 0)
        final_height = video_data.get("height", 0)

    return {
        "type": "embeddable",  # Changed from "video" to "embeddable" for proper rendering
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
        "link": None,  # Will be set later in save_video_to_canvas
        "locked": False,
        "status": "saved",
        "scale": [1, 1],
        "crop": None,
    }
