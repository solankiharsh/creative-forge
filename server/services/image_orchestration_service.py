"""
Image Orchestration Service

This service handles the high-level orchestration of image generation, including:
- Metadata streaming during generation
- Supabase storage upload
- Progress tracking
- Error handling

Individual image providers should focus solely on generation.
"""

import os
import asyncio
import aiohttp
from typing import Optional, Dict, Any, Tuple
from utils.logger_config import logger
from services.storage_service import storage_service


class ImageOrchestrationService:
    """Centralized service for image generation orchestration"""
    
    def __init__(self):
        self.websocket_service = None
        # Store generation metadata per session for progress updates
        self._session_metadata: Dict[str, Dict[str, Any]] = {}
        
    def set_websocket_service(self, websocket_service):
        """Set the websocket service for real-time updates"""
        self.websocket_service = websocket_service
    
    async def generate_image_with_orchestration(
        self,
        provider_func,
        session_id: str,
        canvas_id: str,
        prompt: str,
        model: str,
        aspect_ratio: str = "1:1",
        input_images: Optional[list] = None,
        **kwargs
    ) -> Tuple[str, int, int, str]:
        """
        Orchestrate image generation with real-time metadata streaming and Supabase upload
        
        Args:
            provider_func: The actual image generation function from a provider
            session_id: Chat session ID for websocket updates
            canvas_id: Canvas ID for websocket updates
            prompt: Image generation prompt
            model: Model name
            aspect_ratio: Image aspect ratio
            input_images: Optional input images
            **kwargs: Additional arguments for the provider
            
        Returns:
            Tuple[str, int, int, str]: (mime_type, width, height, filename)
        """
        try:
            # Store metadata for this session to include in all progress updates
            self._session_metadata[session_id] = {
                'prompt': prompt,
                'aspect_ratio': aspect_ratio,
                'model': model,
            }
            
            # Stream initial metadata
            await self._stream_generation_start(session_id, prompt, aspect_ratio, model)
            
            # Call the actual provider function
            mime_type, width, height, filename = await provider_func(
                prompt=prompt,
                model=model,
                aspect_ratio=aspect_ratio,
                input_images=input_images,
                **kwargs
            )
            
            # Stream generation completion
            await self._stream_generation_progress(session_id, 80, "uploading")
            
            # Upload to Supabase Storage
            await self._upload_to_supabase(filename, mime_type, session_id)
            
            # Stream final completion
            await self._stream_generation_progress(session_id, 100, "completed")
            
            # Clear metadata after successful completion
            self._session_metadata.pop(session_id, None)
            
            return mime_type, width, height, filename
            
        except Exception as e:
            logger.error(f"❌ Image orchestration failed: {e}")
            error_msg = str(e)
            await self._stream_generation_error(session_id, error_msg)
            # Clear metadata after error
            self._session_metadata.pop(session_id, None)
            # Don't re-raise - let the caller handle it, but ensure error is sent to frontend
            # This prevents the UI from getting stuck in "thinking" state
            raise e
    
    async def _stream_generation_start(
        self, 
        session_id: str, 
        prompt: str, 
        aspect_ratio: str, 
        model: str
    ):
        """Stream initial generation metadata"""
        if not self.websocket_service:
            return
            
        try:
            await self.websocket_service(session_id, {
                'type': 'image_generation_progress',
                'data': {
                    'prompt': prompt,
                    'aspect_ratio': aspect_ratio,
                    'model': model,
                    'status': 'starting',
                    'progress': 5
                }
            })
        except Exception as e:
            logger.warning(f"⚠️ Failed to stream generation start: {e}")
    
    async def _stream_generation_progress(
        self, 
        session_id: str, 
        progress: int, 
        status: str
    ):
        """Stream generation progress updates with metadata"""
        if not self.websocket_service:
            return
        
        # Get stored metadata for this session
        metadata = self._session_metadata.get(session_id, {})
        
        try:
            await self.websocket_service(session_id, {
                'type': 'image_generation_progress',
                'data': {
                    'prompt': metadata.get('prompt'),
                    'aspect_ratio': metadata.get('aspect_ratio'),
                    'model': metadata.get('model'),
                    'status': status,
                    'progress': progress
                }
            })
        except Exception as e:
            logger.warning(f"⚠️ Failed to stream generation progress: {e}")
    
    async def _stream_generation_error(self, session_id: str, error: str):
        """Stream generation error - send both progress and error events with metadata"""
        if not self.websocket_service:
            return
        
        # Get stored metadata for this session
        metadata = self._session_metadata.get(session_id, {})
            
        try:
            # Send error via image_generation_progress (for UI updates)
            await self.websocket_service(session_id, {
                'type': 'image_generation_progress',
                'data': {
                    'prompt': metadata.get('prompt'),
                    'aspect_ratio': metadata.get('aspect_ratio'),
                    'model': metadata.get('model'),
                    'status': 'error',
                    'error': error,
                    'progress': 0
                }
            })
            
            # Also send as a proper error event (for error handler)
            await self.websocket_service(session_id, {
                'type': 'error',
                'error': error
            })
        except Exception as e:
            logger.warning(f"⚠️ Failed to stream generation error: {e}")
    
    async def _upload_to_supabase(
        self, 
        filename: str, 
        mime_type: str, 
        session_id: str
    ):
        """Upload generated image to Supabase Storage"""
        try:
            from services.config_service import FILES_DIR
            file_path = os.path.join(FILES_DIR, filename)
            
            if not os.path.exists(file_path):
                logger.warning(f"⚠️ File not found for Supabase upload: {file_path}")
                return
            
            with open(file_path, 'rb') as f:
                image_bytes = f.read()
            
            storage_url = await storage_service.upload_file(
                filename,
                image_bytes,
                content_type=mime_type,
                directory='canvases'
            )
            logger.info(f"✅ Uploaded to Supabase Storage: {storage_url}")
            
        except Exception as e:
            logger.warning(f"⚠️ Supabase Storage upload failed: {e}")
            # Continue without failing - local storage is still available


# Global instance
image_orchestration_service = ImageOrchestrationService()
