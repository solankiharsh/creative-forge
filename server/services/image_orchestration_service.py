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
    ) -> Tuple[str, int, int, str, str]:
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
            Tuple[str, int, int, str, str]: (mime_type, width, height, filename, image_url)
        """
        try:
            # Extract provider from model name or kwargs
            provider_name = kwargs.get('provider') or 'unknown'
            if 'freepik' in model.lower():
                provider_name = 'freepik'
            elif 'replicate' in model.lower() or 'flux' in model.lower() or 'ideogram' in model.lower():
                provider_name = 'replicate'
            elif 'openai' in model.lower() or 'gpt' in model.lower():
                provider_name = 'openai'
            elif 'google' in model.lower() or 'gemini' in model.lower() or 'imagen' in model.lower() or 'nano' in model.lower():
                provider_name = 'google'
            
            # Stream initial metadata immediately
            await self._stream_generation_start(session_id, prompt, aspect_ratio, model, provider_name)
            
            # Call the actual provider function
            mime_type, width, height, filename = await provider_func(
                prompt=prompt,
                model=model,
                aspect_ratio=aspect_ratio,
                input_images=input_images,
                **kwargs
            )
            
            # Stream generation completion
            await self._stream_generation_progress(session_id, 80, "uploading", prompt, aspect_ratio, model)
            
            # Upload to Supabase Storage (if file exists locally)
            supabase_url = await self._upload_to_supabase(filename, mime_type, session_id)
            
            # ✅ FIX: Always use Supabase URL if upload succeeded
            from utils.url_utils import is_supabase_url, validate_and_force_supabase_url
            
            if supabase_url and isinstance(supabase_url, str) and is_supabase_url(supabase_url):
                image_url = supabase_url
                logger.info(f"✅ Using Supabase URL from upload: {image_url[:100]}...")
            else:
                # Fallback: get public URL from storage service (will check Supabase first)
                from services.storage_service import storage_service
                image_url = await storage_service.get_public_url(f"canvases/{filename}")
                # Ensure it's a string, not a coroutine
                if not isinstance(image_url, str):
                    logger.warning(f"⚠️ get_public_url returned non-string: {type(image_url)}")
                    image_url = f"{storage_service.storage_url}/object/public/{storage_service.bucket_name}/canvases/{filename}"
                
                # ✅ CRITICAL: Validate and force Supabase URL using utility function
                image_url = validate_and_force_supabase_url(
                    image_url,
                    filename,
                    storage_service,
                    fallback_to_relative=False
                )
            
            # Start background task to handle CDN -> Supabase migration if needed
            asyncio.create_task(self._background_upload_cdn_to_supabase(
                filename, mime_type, session_id, prompt, aspect_ratio, model
            ))
            
            # Stream final completion with metadata preserved
            await self._stream_generation_progress(session_id, 100, "completed", prompt, aspect_ratio, model)
            
            # Return the image URL along with other metadata
            # Store it in a way that image_generation_core can access it
            # We'll attach it to the filename metadata or return it separately
            return mime_type, width, height, filename, image_url
            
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
        model: str,
        provider: Optional[str] = None
    ):
        """Stream initial generation metadata"""
        if not self.websocket_service:
            return
            
        try:
            data = {
                'prompt': prompt,
                'aspect_ratio': aspect_ratio,
                'model': model,
                'status': 'starting',
                'progress': 5
            }
            if provider:
                data['provider'] = provider
            await self.websocket_service(session_id, {
                'type': 'image_generation_progress',
                'data': data
            })
        except Exception as e:
            logger.warning(f"⚠️ Failed to stream generation start: {e}")
    
    async def _stream_generation_progress(
        self, 
        session_id: str, 
        progress: int, 
        status: str,
        prompt: Optional[str] = None,
        aspect_ratio: Optional[str] = None,
        model: Optional[str] = None
    ):
        """Stream generation progress updates with metadata preservation"""
        if not self.websocket_service:
            return
        
        # Get stored metadata for this session
        metadata = self._session_metadata.get(session_id, {})
        
        try:
            data = {
                'status': status,
                'progress': progress
            }
            # Preserve metadata in all progress updates
            if prompt:
                data['prompt'] = prompt
            if aspect_ratio:
                data['aspect_ratio'] = aspect_ratio
            if model:
                data['model'] = model
                
            await self.websocket_service(session_id, {
                'type': 'image_generation_progress',
                'data': data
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
    ) -> Optional[str]:
        """Upload generated image to Supabase Storage and return the public URL"""
        try:
            from services.config_service import FILES_DIR
            file_path = os.path.join(FILES_DIR, filename)
            
            if not os.path.exists(file_path):
                logger.warning(f"⚠️ File not found for Supabase upload: {file_path}")
                return None
            
            with open(file_path, 'rb') as f:
                image_bytes = f.read()
            
            storage_url = await storage_service.upload_file(
                filename,
                image_bytes,
                content_type=mime_type,
                directory='canvases'
            )
            logger.info(f"✅ Uploaded to Supabase Storage: {storage_url}")
            return storage_url
            
        except Exception as e:
            logger.warning(f"⚠️ Supabase Storage upload failed: {e}")
            # Continue without failing - local storage is still available
            return None
    
    async def _background_upload_cdn_to_supabase(
        self,
        filename: str,
        mime_type: str,
        session_id: str,
        prompt: Optional[str] = None,
        aspect_ratio: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        Background task to download from CDN and upload to Supabase
        This ensures images don't expire when CDN URLs expire
        """
        try:
            from services.config_service import FILES_DIR
            import os
            
            # Check if there's a CDN metadata file
            base_name = os.path.splitext(filename)[0]
            cdn_metadata_path = os.path.join(FILES_DIR, f'{base_name}.cdn.txt')
            
            if not os.path.exists(cdn_metadata_path):
                # No CDN URL to migrate
                return
            
            # Read the CDN URL
            with open(cdn_metadata_path, 'r') as f:
                cdn_url = f.read().strip()
            
            if not cdn_url or 'cdn-magnific.freepik.com' not in cdn_url:
                # Not a CDN URL that needs migration
                return
            
            logger.info(f"🔄 Starting background upload from CDN to Supabase: {filename}")
            
            # Download from CDN with SSL context that doesn't verify certificates
            # (Freepik CDN has SSL certificate issues)
            import ssl
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.get(cdn_url, timeout=aiohttp.ClientTimeout(total=60.0)) as response:
                    if response.status == 200:
                        image_bytes = await response.read()
                        
                        # Upload to Supabase
                        supabase_url = await storage_service.upload_file(
                            filename,
                            image_bytes,
                            content_type=mime_type,
                            directory='canvases'
                        )
                        
                        logger.info(f"✅ Background upload complete: {filename} -> {supabase_url[:100]}...")
                        
                        # Update the .cdn.txt file to point to Supabase URL
                        # This way future requests will use Supabase instead of CDN
                        with open(cdn_metadata_path, 'w') as f:
                            f.write(supabase_url)
                        
                        logger.info(f"📝 Updated CDN metadata to point to Supabase: {filename}")
                        
                        # Notify frontend that URL has been updated (optional)
                        if self.websocket_service:
                            try:
                                await self.websocket_service(session_id, {
                                    'type': 'image_generation_progress',
                                    'data': {
                                        'status': 'url_updated',
                                        'progress': 100,
                                        'prompt': prompt,
                                        'aspect_ratio': aspect_ratio,
                                        'model': model,
                                        'supabase_url': supabase_url
                                    }
                                })
                            except Exception as e:
                                logger.warning(f"⚠️ Failed to notify URL update: {e}")
                    else:
                        logger.warning(f"⚠️ Failed to download from CDN (status {response.status}): {cdn_url[:100]}...")
                        
        except Exception as e:
            logger.warning(f"⚠️ Background CDN upload failed (non-critical): {e}")
            # Don't raise - this is a background task and shouldn't fail the main flow


# Global instance
image_orchestration_service = ImageOrchestrationService()
