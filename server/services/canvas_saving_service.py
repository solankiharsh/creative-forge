"""
Unified Canvas Saving Service

This service provides a robust, DRY, and KISS-compliant way to save media (images, videos) to canvas.
It consolidates all the duplicated logic from image_canvas_utils.py and video_canvas_utils.py.

Key principles:
- DRY: No duplication of canvas data management logic
- KISS: Simple, clear interfaces and responsibilities
- Single Responsibility: Each class has one clear purpose
- Open/Closed: Easy to extend for new media types
"""

import errno
import os
import json
import secrets
import time
import asyncio
import shutil
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional, Tuple, List, Union
from dataclasses import dataclass
from enum import Enum

try:
    from services.db_service import db_service
except ImportError as e:
    print(f"⚠️  Database service import failed: {e}")
    print("   Falling back to SQLite...")
    from services.db_service_sqlite import DatabaseService
    db_service = DatabaseService()
from services.storage_service import storage_service
from services.websocket_service import send_to_websocket
from tools.utils.image_utils import get_image_info_and_save
from utils.logger_config import logger
from services.config_service import FILES_DIR


class MediaType(Enum):
    """Supported media types for canvas saving"""
    IMAGE = "image"
    VIDEO = "video"


@dataclass
class MediaFile:
    """Represents a media file with all necessary metadata"""
    filename: str
    mime_type: str
    width: int
    height: int
    file_id: str
    url: str
    created: int
    media_type: MediaType


@dataclass
class CanvasElement:
    """Represents a canvas element with positioning and metadata"""
    id: str
    type: str
    x: float
    y: float
    width: float
    height: float
    angle: float
    strokeColor: str
    backgroundColor: str
    fillStyle: str
    strokeWidth: int
    strokeStyle: str
    roughness: int
    opacity: int
    groupIds: List[str]
    frameId: Optional[str]
    roundness: Optional[Dict[str, Any]]
    seed: int
    versionNonce: int
    isDeleted: bool
    updated: int
    link: Optional[str]
    fileId: Optional[str]
    status: str
    points: List[List[float]]
    lastCommittedPoint: Optional[List[float]]
    startBinding: Optional[Dict[str, Any]]
    endBinding: Optional[Dict[str, Any]]
    startArrowhead: Optional[str]
    endArrowhead: Optional[str]
    boundElements: Optional[List[Dict[str, Any]]]
    customData: Optional[Dict[str, Any]]


class CanvasLockManager:
    """Thread-safe canvas locking mechanism"""
    
    def __init__(self):
        self._locks: Dict[str, asyncio.Lock] = {}
    
    @asynccontextmanager
    async def lock_canvas(self, canvas_id: str):
        """Acquire a lock for a specific canvas to ensure atomic operations"""
        if canvas_id not in self._locks:
            self._locks[canvas_id] = asyncio.Lock()
        
        async with self._locks[canvas_id]:
            yield


class MediaProcessor(ABC):
    """Abstract base class for processing different media types"""
    
    @abstractmethod
    async def process_media(
        self, 
        source: str, 
        output_path: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, int, int, str]:
        """
        Process media file and return metadata
        
        Returns:
            Tuple of (mime_type, width, height, extension)
        """
        pass


class ImageProcessor(MediaProcessor):
    """Handles image processing and metadata extraction"""
    
    async def process_media(
        self, 
        source: str, 
        output_path: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, int, int, str]:
        """Process image file and extract metadata"""
        return await get_image_info_and_save(
            source, 
            output_path, 
            is_b64=False, 
            metadata=metadata
        )


class VideoProcessor(MediaProcessor):
    """Handles video processing and metadata extraction"""
    
    async def process_media(
        self, 
        source: str, 
        output_path: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, int, int, str]:
        """Process video file and extract metadata"""
        import aiohttp
        import aiofiles
        from PIL import Image
        import subprocess
        
        try:
            # Check if source is a local file path
            if os.path.exists(source) and os.path.isfile(source):
                # Source is a local file - atomic move to output path (avoids TOCTOU race)
                video_path = f"{output_path}.mp4"
                try:
                    os.rename(source, video_path)
                    logger.info(f"📹 Moved video file: {source} -> {video_path}")
                except FileExistsError:
                    # Destination already exists from concurrent request; discard duplicate source
                    try:
                        os.remove(source)
                        logger.warning(f"⚠️ Destination exists, removed duplicate source: {source}")
                    except FileNotFoundError:
                        pass  # Already removed
                except OSError as e:
                    if e.errno == errno.EXDEV:
                        # Cross-device: fallback to copy+delete
                        shutil.copy2(source, video_path)
                        os.remove(source)
                        logger.info(f"📹 Copied video file (cross-device): {source} -> {video_path}")
                    else:
                        raise
            elif source.startswith('/api/file/'):
                # Relative URL - construct full path from FILES_DIR
                filename = source.replace('/api/file/', '')
                video_path = os.path.join(FILES_DIR, filename)
                if not os.path.exists(video_path):
                    raise Exception(f"Video file not found: {video_path}")
                logger.info(f"📹 Using video file from /api/file/: {video_path}")
            else:
                # Download video file from URL
                logger.info(f"📹 Downloading video from URL: {source[:100]}...")
                async with aiohttp.ClientSession() as session:
                    async with session.get(source) as response:
                        if response.status != 200:
                            raise Exception(f"Failed to download video: HTTP {response.status}")
                        
                        video_data = await response.read()
                
                # Save video file
                video_path = f"{output_path}.mp4"
                async with aiofiles.open(video_path, 'wb') as f:
                    await f.write(video_data)
            
            # Extract video metadata using ffprobe
            try:
                result = subprocess.run([
                    'ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', '-show_streams', video_path
                ], capture_output=True, text=True, check=True)
                
                video_info = json.loads(result.stdout)
                video_stream = next((s for s in video_info['streams'] if s['codec_type'] == 'video'), None)
                
                if video_stream:
                    width = int(video_stream.get('width', 1280))
                    height = int(video_stream.get('height', 720))
                else:
                    width, height = 1280, 720
                    
            except FileNotFoundError:
                # ffprobe not installed - use default HD dimensions
                logger.warning("⚠️ ffprobe not found. Using default video dimensions (1280x720). Install FFmpeg for accurate metadata extraction.")
                width, height = 1280, 720
            except (subprocess.CalledProcessError, KeyError, ValueError, json.JSONDecodeError) as e:
                # Fallback to default dimensions if ffprobe fails for any other reason
                logger.warning(f"⚠️ ffprobe failed to extract metadata: {e}. Using default dimensions (1280x720)")
                width, height = 1280, 720
            
            return "video/mp4", width, height, "mp4"
            
        except Exception as e:
            logger.error(f"❌ Video processing failed: {e}")
            raise


class CanvasElementFactory:
    """Factory for creating canvas elements based on media type"""
    
    @staticmethod
    async def create_element(
        media_file: MediaFile,
        canvas_id: str,
        canvas_data: Dict[str, Any],
        frame_metadata: Optional[Dict[str, Any]] = None
    ) -> CanvasElement:
        """Create a canvas element based on media type and metadata"""
        
        # Generate unique element ID
        element_id = f"{media_file.media_type.value}_{media_file.file_id}"
        
        # Calculate position using improved algorithm (async)
        x, y = await CanvasElementFactory._calculate_position(
            canvas_data.get('elements', []),
            media_file.width,
            media_file.height,
            frame_metadata
        )
        
        # Base element properties
        base_props = {
            "id": element_id,
            "x": x,
            "y": y,
            "width": float(media_file.width),
            "height": float(media_file.height),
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
            "points": [[0, 0], [float(media_file.width), float(media_file.height)]],
            "lastCommittedPoint": None,
            "startBinding": None,
            "endBinding": None,
            "startArrowhead": None,
            "endArrowhead": None,
            "boundElements": None,
            "customData": None,
        }
        
        # Add media-specific properties
        if media_file.media_type == MediaType.IMAGE:
            base_props.update({
                "type": "image",
                "fileId": media_file.file_id,
                "link": None,
            })
        elif media_file.media_type == MediaType.VIDEO:
            base_props.update({
                "type": "embeddable",
                "fileId": media_file.file_id,  # So frontend can resolve file from canvas_data.files
                "link": media_file.url,
            })
        
        return CanvasElement(**base_props)
    
    @staticmethod
    async def _calculate_position(
        existing_elements: List[Dict[str, Any]], 
        width: int, 
        height: int,
        frame_metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[float, float]:
        """
        Calculate position for new element using improved positioning algorithm
        
        Uses find_next_best_element_position for proper row-based placement
        """
        # If frame metadata is provided, use frame position
        if frame_metadata:
            frame_x = frame_metadata.get('frame_x', 0)
            frame_y = frame_metadata.get('frame_y', 0)
            frame_width = frame_metadata.get('frame_width', width)
            frame_height = frame_metadata.get('frame_height', height)
            
            # Center the content within the frame
            centered_x = frame_x + (frame_width - width) / 2
            centered_y = frame_y + (frame_height - height) / 2
            
            logger.info(f"📐 Frame positioning: x={centered_x}, y={centered_y}")
            return float(centered_x), float(centered_y)
        
        # Use improved positioning algorithm
        from utils.canvas import find_next_best_element_position
        
        # Prepare canvas_data structure for positioning function
        canvas_data = {
            'elements': existing_elements
        }
        
        # Calculate position using the improved algorithm
        x, y = await find_next_best_element_position(canvas_data)
        
        logger.info(f"📐 Calculated position: x={x}, y={y} for element {width}x{height}")
        return float(x), float(y)


class CanvasSavingService:
    """
    Unified service for saving media to canvas
    
    This service consolidates all canvas saving logic and provides a clean,
    maintainable interface for saving images and videos to canvas.
    """
    
    def __init__(self):
        self.lock_manager = CanvasLockManager()
        self.processors = {
            MediaType.IMAGE: ImageProcessor(),
            MediaType.VIDEO: VideoProcessor(),
        }
        self.element_factory = CanvasElementFactory()
    
    async def save_media_to_canvas(
        self,
        session_id: str,
        canvas_id: str,
        media_source: str,
        media_type: MediaType,
        frame_metadata: Optional[Dict[str, Any]] = None,
        custom_metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Save media (image/video) to canvas with proper error handling and atomicity
        
        Args:
            session_id: Session ID for notifications
            canvas_id: Canvas ID to save to
            media_source: URL or path to media file
            media_type: Type of media (IMAGE/VIDEO)
            frame_metadata: Optional frame positioning metadata
            custom_metadata: Optional custom metadata for processing
            
        Returns:
            str: URL of the saved media file
        """
        logger.info(f"🎨 Starting {media_type.value} save to canvas: {canvas_id}")
        
        try:
            # Generate unique file ID
            file_id = await self._generate_file_id(media_type)
            
            # Process media file
            processor = self.processors[media_type]
            output_path = os.path.join(FILES_DIR, file_id)
            
            mime_type, width, height, extension = await processor.process_media(
                media_source, 
                output_path, 
                custom_metadata
            )
            
            filename = f"{file_id}.{extension}"
            logger.info(f"✅ {media_type.value.title()} processed: {filename} ({width}x{height})")
            
            # Upload to Supabase Storage
            storage_url = await self._upload_to_storage(filename, mime_type)
            
            # Create media file object
            media_file = MediaFile(
                filename=filename,
                mime_type=mime_type,
                width=width,
                height=height,
                file_id=file_id,
                url=storage_url,
                created=int(time.time() * 1000),
                media_type=media_type
            )
            
            # Save to canvas with atomic operation
            await self._save_to_canvas_atomic(
                session_id, 
                canvas_id, 
                media_file, 
                frame_metadata
            )
            
            logger.info(f"✅ {media_type.value.title()} saved to canvas successfully")
            return storage_url
            
        except Exception as e:
            logger.error(f"❌ Failed to save {media_type.value} to canvas: {e}")
            raise
    
    async def _generate_file_id(self, media_type: MediaType) -> str:
        """Generate unique file ID using cryptographically secure random (128-bit entropy)."""
        random_id = secrets.token_urlsafe(16)
        return f"{media_type.value}_{random_id}"
    
    async def _upload_to_storage(self, filename: str, mime_type: str) -> str:
        """Upload file to Supabase Storage and return public URL"""
        try:
            # For videos, Supabase Storage has restrictions on mime types
            # Skip Supabase upload for videos and use local storage
            if mime_type.startswith("video/"):
                logger.info(f"📹 Video file - using local storage (Supabase doesn't support video mime types)")
                return f"/api/file/{filename}"
            
            # Upload to Supabase Storage for images
            file_path = os.path.join(FILES_DIR, filename)
            
            # Read file content
            with open(file_path, 'rb') as f:
                file_content = f.read()
            
            # Upload to Supabase
            storage_url = await storage_service.upload_file(
                file_path=filename,
                file_data=file_content,
                content_type=mime_type,
                directory="canvases"
            )
            
            logger.info(f"✅ Uploaded to Supabase Storage: {storage_url}")
            return storage_url
            
        except Exception as e:
            logger.error(f"❌ Supabase upload failed: {e}")
            logger.exception("Full traceback:")
            # Fallback to relative URL (works with HTTPS)
            # Never use absolute localhost URLs as they cause Mixed Content errors
            return f"/api/file/{filename}"
    
    async def _save_to_canvas_atomic(
        self,
        session_id: str,
        canvas_id: str,
        media_file: MediaFile,
        frame_metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Atomically save media to canvas with proper locking"""
        
        async with self.lock_manager.lock_canvas(canvas_id):
            # Fetch canvas data
            canvas = await db_service.get_canvas_data(canvas_id)
            if canvas is None:
                canvas = {'data': {}}
            
            canvas_data = canvas.get('data', {})
            
            # Ensure required keys exist
            if 'elements' not in canvas_data:
                canvas_data['elements'] = []
            if 'files' not in canvas_data:
                canvas_data['files'] = {}
            
            logger.info(
                f"📊 Canvas data loaded: elements={len(canvas_data.get('elements', []))}, "
                f"files={len(canvas_data.get('files', {}))}"
            )
            
            # Create canvas element (async)
            logger.info(f"🎨 Creating canvas element for {media_file.media_type.value}: {media_file.filename}")
            element = await self.element_factory.create_element(
                media_file, 
                canvas_id, 
                canvas_data, 
                frame_metadata
            )
            
            logger.info(
                f"✅ Created element: id={element.id}, type={element.type}, "
                f"position=({element.x}, {element.y}), size={element.width}x{element.height}, "
                f"fileId={element.fileId}"
            )
            
            # Create file data
            file_data = {
                'mimeType': media_file.mime_type,
                'id': media_file.file_id,
                'dataURL': media_file.url,
                'created': media_file.created,
            }
            
            # Update canvas data
            canvas_data['elements'].append(element.__dict__)
            canvas_data['files'][media_file.file_id] = file_data
            
            logger.info(
                f"📝 Updated canvas data: elements={len(canvas_data['elements'])}, "
                f"files={len(canvas_data['files'])}"
            )
            
            # Save to database
            await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data))
            logger.info(f"💾 Saved canvas data to database")
            
            # Send WebSocket notification
            await self._send_notification(session_id, canvas_id, element, file_data, media_file)
    
    async def _send_notification(
        self,
        session_id: str,
        canvas_id: str,
        element: CanvasElement,
        file_data: Dict[str, Any],
        media_file: MediaFile
    ) -> None:
        """Send WebSocket notification about new media"""
        
        event_type = f"{media_file.media_type.value}_generated"
        
        # Match the expected frontend format (SessionImageGeneratedEvent / SessionVideoGeneratedEvent)
        payload = {
            'type': event_type,
            'session_id': session_id,
            'canvas_id': canvas_id,
            'element': element.__dict__,
            'file': file_data,
            'image_url': media_file.url,  # Use 'image_url' for images to match frontend expectation
            'url': media_file.url,  # Keep 'url' for backward compatibility
        }
        if media_file.media_type == MediaType.VIDEO:
            payload['video_url'] = media_file.url  # Frontend expects video_url for video_generated
        
        logger.info(f"📡 Broadcasting {event_type} event:")
        logger.info(f"   session_id: {session_id}")
        logger.info(f"   canvas_id: {canvas_id}")
        logger.info(f"   element_id: {element.id}")
        logger.info(f"   element_position: ({element.x}, {element.y})")
        logger.info(f"   file_id: {media_file.file_id}")
        logger.info(f"   url: {media_file.url[:100]}...")
        
        await send_to_websocket(session_id, payload)
        
        logger.info(f"✅ {event_type} notification sent successfully")


# Global service instance
canvas_saving_service = CanvasSavingService()


# Convenience functions for backward compatibility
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
    """Backward compatibility wrapper for image saving"""
    # For backward compatibility, we need to handle the case where filename is already processed
    # This is a temporary solution - ideally all callers should use the new service directly
    
    # Create a temporary media file object
    media_file = MediaFile(
        filename=filename,
        mime_type=mime_type,
        width=width,
        height=height,
        file_id=filename,  # Use filename as file_id for compatibility
        url="",  # Will be set by the service
        created=int(time.time() * 1000),
        media_type=MediaType.IMAGE
    )
    
    # Use the new service for the atomic save operation
    async with canvas_saving_service.lock_manager.lock_canvas(canvas_id):
        canvas = await db_service.get_canvas_data(canvas_id)
        if canvas is None:
            canvas = {'data': {}}
        
        canvas_data = canvas.get('data', {})
        if 'elements' not in canvas_data:
            canvas_data['elements'] = []
        if 'files' not in canvas_data:
            canvas_data['files'] = {}
        
        # Use provided URL if available, but verify it actually works
        url = None
        if image_url and not (image_url.startswith('http://localhost') or image_url.startswith('http://127.0.0.1')):
            # If it's a Supabase URL, verify the file actually exists
            if 'supabase' in image_url.lower() or 'storage' in image_url.lower():
                try:
                    # Extract filename from URL or use provided filename
                    file_exists = await storage_service.file_exists(f"canvases/{filename}")
                    if file_exists:
                        url = image_url
                        logger.info(f"✅ Verified Supabase URL exists: {url[:100]}...")
                    else:
                        logger.warning(f"⚠️ Provided Supabase URL doesn't exist, checking local file: {filename}")
                        # File doesn't exist in Supabase, check if it exists locally
                        from services.config_service import FILES_DIR
                        import os
                        local_file_path = os.path.join(FILES_DIR, filename)
                        if os.path.exists(local_file_path):
                            url = f"/api/file/{filename}"
                            logger.info(f"✅ File exists locally, using local URL: {url}")
                        else:
                            logger.error(f"❌ File doesn't exist locally or in Supabase: {filename}")
                            url = f"/api/file/{filename}"  # Still use local URL, might be created soon
                except Exception as e:
                    logger.warning(f"⚠️ Could not verify Supabase URL, using local fallback: {e}")
                    url = f"/api/file/{filename}"
            else:
                # Not a Supabase URL, use as-is (could be CDN or local)
                url = image_url
                logger.info(f"✅ Using provided URL (non-Supabase): {url[:100]}...")
        else:
            # Upload to Supabase Storage first (if not already there)
            # This ensures files are available in production where local storage is ephemeral
            try:
                # Check if file already exists in Supabase Storage
                file_exists = await storage_service.file_exists(f"canvases/{filename}")
                if file_exists:
                    url = await storage_service.get_public_url(f"canvases/{filename}")
                    # Verify it's actually a Supabase URL, not a localhost fallback
                    if url and isinstance(url, str) and not url.startswith('http://localhost') and not url.startswith('http://127.0.0.1'):
                        logger.info(f"✅ File already in Supabase Storage: {url[:100]}...")
                    else:
                        # get_public_url returned a localhost fallback, so file doesn't actually exist in Supabase
                        logger.info(f"📤 File not actually in Supabase Storage (got localhost fallback), trying to upload: {filename}")
                        try:
                            url = await canvas_saving_service._upload_to_storage(filename, mime_type)
                            logger.info(f"✅ Uploaded to Supabase Storage: {url[:100]}...")
                        except Exception as upload_err:
                            logger.warning(f"⚠️ Upload failed, using local fallback: {upload_err}")
                            url = f"/api/file/{filename}"
                else:
                    logger.info(f"📤 File not in Supabase Storage yet, trying to upload: {filename}")
                    # File not in Supabase yet, upload it now
                    try:
                        url = await canvas_saving_service._upload_to_storage(filename, mime_type)
                        logger.info(f"✅ Uploaded to Supabase Storage: {url[:100]}...")
                    except Exception as upload_err:
                        logger.warning(f"⚠️ Upload failed, using local fallback: {upload_err}")
                        url = f"/api/file/{filename}"
            except Exception as upload_error:
                logger.error(f"❌ Supabase Storage check/upload failed: {upload_error}")
                logger.exception("Full traceback:")
                # Fallback to relative URL (works with HTTPS)
                # Never use absolute localhost URLs as they cause Mixed Content errors
                environment = os.getenv('ENVIRONMENT', 'dev')
                if environment not in ['local', 'development']:
                    logger.error(f"❌ CRITICAL: Failed to upload to Supabase Storage in {environment} environment. File {filename} may not be accessible.")
                url = f"/api/file/{filename}"
                logger.warning(f"⚠️ Using relative URL fallback: {url}")
        
        # ✅ FINAL VERIFICATION: Ensure file exists locally before using any URL
        # This prevents blank placeholders in the canvas
        from services.config_service import FILES_DIR
        import os
        local_file_path = os.path.join(FILES_DIR, filename)
        
        if not os.path.exists(local_file_path):
            logger.error(f"❌ CRITICAL: File doesn't exist locally: {filename}")
            logger.error(f"   Expected path: {local_file_path}")
            # Still set URL but log error - file might be created by another process
            # But use local URL format so frontend can handle it
            if not url or url.startswith("http"):
                url = f"/api/file/{filename}"
        else:
            # File exists locally - if URL is Supabase but file doesn't exist there, use local
            if url and ("supabase" in url.lower() or "storage" in url.lower()):
                try:
                    file_exists_in_supabase = await storage_service.file_exists(f"canvases/{filename}")
                    if not file_exists_in_supabase:
                        logger.warning(f"⚠️ Supabase URL provided but file doesn't exist there, using local URL: {filename}")
                        url = f"/api/file/{filename}"
                except Exception as e:
                    logger.warning(f"⚠️ Could not verify Supabase file existence, using local URL: {e}")
                    url = f"/api/file/{filename}"
        
        logger.info(f"✅ Final URL for canvas: {url[:100]}... (file exists locally: {os.path.exists(local_file_path)})")
        media_file.url = url
        
        # Create element and file data
        element = await canvas_saving_service.element_factory.create_element(
            media_file, canvas_id, canvas_data, frame_metadata
        )
        
        file_data = {
            'mimeType': mime_type,
            'id': filename,
            'dataURL': url,
            'created': int(time.time() * 1000),
        }
        
        # Update canvas
        canvas_data['elements'].append(element.__dict__)
        canvas_data['files'][filename] = file_data
        
        await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data))
        
        # Send notification
        await canvas_saving_service._send_notification(
            session_id, canvas_id, element, file_data, media_file
        )
        
        return url


async def save_video_to_canvas(
    session_id: str,
    canvas_id: str,
    video_url: str,
    frame_metadata: Optional[Dict[str, Any]] = None
) -> Tuple[str, Dict[str, Any], Dict[str, Any]]:
    """Backward compatibility wrapper for video saving"""
    # Use the new service
    final_url = await canvas_saving_service.save_media_to_canvas(
        session_id=session_id,
        canvas_id=canvas_id,
        media_source=video_url,
        media_type=MediaType.VIDEO,
        frame_metadata=frame_metadata
    )
    
    # Return format expected by existing code
    file_id = f"video_{int(time.time() * 1000)}"
    file_data = {
        "mimeType": "video/mp4",
        "id": file_id,
        "dataURL": final_url,
        "created": int(time.time() * 1000),
    }
    
    # Create a dummy element for backward compatibility
    element_data = {
        "id": f"video_{file_id}",
        "type": "embeddable",
        "link": final_url,
        "x": 0,
        "y": 0,
        "width": 320,
        "height": 180,
    }
    
    return final_url, file_data, element_data
