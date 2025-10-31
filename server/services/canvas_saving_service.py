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

import os
import json
import time
import asyncio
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
            # Download video file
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
                    width = int(video_stream.get('width', 320))
                    height = int(video_stream.get('height', 180))
                else:
                    width, height = 320, 180
                    
            except (subprocess.CalledProcessError, KeyError, ValueError):
                # Fallback to default dimensions if ffprobe fails
                width, height = 320, 180
            
            return "video/mp4", width, height, "mp4"
            
        except Exception as e:
            logger.error(f"❌ Video processing failed: {e}")
            raise


class CanvasElementFactory:
    """Factory for creating canvas elements based on media type"""
    
    @staticmethod
    def create_element(
        media_file: MediaFile,
        canvas_id: str,
        canvas_data: Dict[str, Any],
        frame_metadata: Optional[Dict[str, Any]] = None
    ) -> CanvasElement:
        """Create a canvas element based on media type and metadata"""
        
        # Generate unique element ID
        element_id = f"{media_file.media_type.value}_{media_file.file_id}"
        
        # Calculate position (avoid overlapping with existing elements)
        x, y = CanvasElementFactory._calculate_position(
            canvas_data.get('elements', []),
            media_file.width,
            media_file.height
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
                "fileId": None,
                "link": media_file.url,
            })
        
        return CanvasElement(**base_props)
    
    @staticmethod
    def _calculate_position(
        existing_elements: List[Dict[str, Any]], 
        width: int, 
        height: int
    ) -> Tuple[float, float]:
        """Calculate position for new element to avoid overlaps"""
        if not existing_elements:
            return 0.0, 0.0
        
        # Simple grid-based positioning
        cols = 3
        row = len(existing_elements) // cols
        col = len(existing_elements) % cols
        
        x = col * (width + 50)  # 50px spacing
        y = row * (height + 50)
        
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
            file_id = self._generate_file_id(media_type)
            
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
        """Generate unique file ID based on media type"""
        timestamp = int(time.time() * 1000)
        random_suffix = os.urandom(4).hex()
        return f"{media_type.value}_{timestamp}_{random_suffix}"
    
    async def _upload_to_storage(self, filename: str, mime_type: str) -> str:
        """Upload file to Supabase Storage and return public URL"""
        try:
            # Upload to Supabase Storage
            file_path = os.path.join(FILES_DIR, filename)
            
            # Read file content
            with open(file_path, 'rb') as f:
                file_content = f.read()
            
            # Upload to Supabase
            storage_url = await storage_service.upload_file(
                file_content=file_content,
                file_path=f"canvases/{filename}",
                mime_type=mime_type
            )
            
            logger.info(f"✅ Uploaded to Supabase Storage: {storage_url}")
            return storage_url
            
        except Exception as e:
            logger.error(f"❌ Supabase upload failed: {e}")
            # Fallback to local URL
            port = os.getenv('BACKEND_PORT', '57988')
            return f"http://localhost:{port}/api/file/{filename}"
    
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
            
            # Create canvas element
            element = self.element_factory.create_element(
                media_file, 
                canvas_id, 
                canvas_data, 
                frame_metadata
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
            
            # Save to database
            await db_service.save_canvas_data(canvas_id, json.dumps(canvas_data))
            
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
        
        await send_to_websocket(session_id, {
            'type': event_type,
            'session_id': session_id,
            'canvas_id': canvas_id,
            'element': element.__dict__,
            'file': file_data,
            'url': media_file.url,
        })
        
        logger.info(f"📡 Sent {event_type} notification to frontend")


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
        
        # Get Supabase URL
        try:
            url = storage_service.get_public_url(f"canvases/{filename}")
        except Exception as e:
            logger.error(f"❌ Supabase URL failed: {e}")
            port = os.getenv('BACKEND_PORT', '57988')
            url = f"http://localhost:{port}/api/file/{filename}"
        
        media_file.url = url
        
        # Create element and file data
        element = canvas_saving_service.element_factory.create_element(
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
