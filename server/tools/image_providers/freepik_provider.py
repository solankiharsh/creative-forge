"""
Freepik Image Provider - Supports Imagen3, Seedream v4, and Gemini 2.5 Flash
Uses unified Freepik service following Seedream pattern
"""

import os
import json
import aiohttp
import asyncio
import ssl
import time
from typing import Dict, Any, Optional, Tuple
from .image_base_provider import ImageProviderBase
from services.freepik_unified_service import freepik_unified_service
from ..utils.image_utils import get_image_info_and_save, generate_image_id
from services.config_service import FILES_DIR
from utils.logger_config import logger


class FreepikImageProvider(ImageProviderBase):
    """Freepik image generation provider - supports Imagen3, Seedream v4, and Gemini 2.5 Flash"""

    def __init__(self):
        super().__init__()
        self.service = freepik_unified_service

    async def generate(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str = "square_1_1",
        input_images: Optional[list[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, int, int, str]:
        """
        Generate image using Freepik API (Imagen3, Seedream v4, or Gemini 2.5 Flash)
        
        Routes to appropriate service based on model:
        - 'freepik-gemini' -> Gemini 2.5 Flash service
        - 'freepik-seedream-v4' -> Seedream v4 service
        - 'freepik-imagen3' -> Imagen3 service
        
        Returns:
            Tuple of (mime_type, width, height, filename)
        """
        # Route to appropriate service based on model
        if 'gemini' in model.lower():
            return await self._generate_with_gemini(prompt, aspect_ratio, input_images, metadata)
        elif 'seedream' in model.lower():
            return await self._generate_with_seedream(prompt, aspect_ratio, input_images, metadata)
        else:
            return await self._generate_with_imagen3(prompt, aspect_ratio, metadata)

    async def _generate_with_seedream(
        self,
        prompt: str,
        aspect_ratio: str,
        input_images: Optional[list[str]],
        metadata: Optional[Dict[str, Any]],
    ) -> Tuple[str, int, int, str]:
        """Generate image using Freepik Seedream v4"""
        if not self.service.is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        print(f"🎨 Generating image with Freepik Seedream v4: {prompt[:100]}...")

        # Map aspect ratio to Freepik format
        freepik_aspect_ratio = self._map_aspect_ratio(aspect_ratio)

        # Create progress callback if session_id is available in metadata
        # Use orchestration service to ensure metadata is included in all progress updates
        progress_callback = None
        session_id = metadata.get('session_id') if metadata else None
        if session_id:
            from services.image_orchestration_service import image_orchestration_service
            async def progress_cb(status: str, progress: int):
                try:
                    # Use orchestration service to send progress with metadata
                    await image_orchestration_service._stream_generation_progress(
                        session_id, progress, status
                    )
                except Exception as e:
                    print(f"⚠️ Failed to send progress update: {e}")
            progress_callback = progress_cb

        # Generate image using unified service
        try:
            result = await self.service.generate_image(
                model='seedream-v4',
                prompt=prompt,
                aspect_ratio=freepik_aspect_ratio,
                guidance_scale=2.5,
                seed=None,
                reference_images=input_images if input_images else None,
                progress_callback=progress_callback,
            )
        except Exception as e:
            error_msg = str(e)
            if "HTTP 429" in error_msg or "free trial usage limit" in error_msg.lower():
                raise Exception(f"Freepik Seedream v4 service hit its free trial usage limit (HTTP 429) - meaning it can't generate more images right now. Please try using Google Gemini 2.5 Flash or Imagen 4 instead.")
            else:
                raise e

        result_urls = result.get('result_urls', [])
        if not result_urls:
            raise Exception("No image URLs returned from Freepik Seedream v4")

        image_url = result_urls[0]
        print(f"✅ Freepik Seedream v4 image generated: {image_url}")

        # For Freepik CDN URLs, download and save to Supabase for gallery visibility
        # We still use CDN initially for fast display, but upload to Supabase immediately
        if 'cdn-magnific.freepik.com' in image_url or 'freepik.com' in image_url:
            logger.info(f"🌐 Downloading Freepik CDN image for Supabase upload: {image_url[:100]}...")
            
            try:
                import aiohttp
                # Create SSL context that doesn't verify certificates (for CDN SSL issues)
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
                
                # Create connector with custom SSL context
                connector = aiohttp.TCPConnector(ssl=ssl_context)
                
                async with aiohttp.ClientSession(connector=connector) as session:
                    async with session.get(image_url, timeout=aiohttp.ClientTimeout(total=30.0)) as response:
                        if response.status == 200:
                            # Download the full image
                            image_data = await response.read()
                            
                            from PIL import Image
                            from io import BytesIO
                            with Image.open(BytesIO(image_data)) as img:
                                width, height = img.size
                            
                            # Determine mime type from URL or image data
                            if image_url.endswith('.jpeg') or image_url.endswith('.jpg'):
                                mime_type = 'image/jpeg'
                                extension = 'jpg'
                            elif image_url.endswith('.png'):
                                mime_type = 'image/png'
                                extension = 'png'
                            elif image_url.endswith('.webp'):
                                mime_type = 'image/webp'
                                extension = 'webp'
                            else:
                                # Default based on image format
                                mime_type = 'image/jpeg'
                                extension = 'jpg'
                            
                            # Generate a filename
                            image_id = generate_image_id()
                            filename = f'{image_id}.{extension}'
                            
                            # Save image to local file
                            file_path = os.path.join(FILES_DIR, filename)
                            with open(file_path, 'wb') as f:
                                f.write(image_data)
                            
                            logger.info(f"💾 Saved Freepik image locally: {file_path}")
                            
                            # Upload to Supabase immediately so it appears in gallery
                            supabase_url = None
                            try:
                                from services.storage_service import storage_service
                                supabase_url = await storage_service.upload_file(
                                    filename,
                                    image_data,
                                    content_type=mime_type,
                                    directory='canvases'
                                )
                                logger.info(f"✅ Uploaded Freepik image to Supabase: {supabase_url[:100]}...")
                            except Exception as upload_error:
                                logger.warning(f"⚠️ Failed to upload to Supabase immediately: {upload_error}")
                                # Continue anyway - background task will retry
                            
                            # ✅ FIX: Update metadata file with Supabase URL if available
                            # This ensures get_public_url() returns Supabase URL instead of CDN URL
                            cdn_metadata_path = os.path.join(FILES_DIR, f'{image_id}.cdn.txt')
                            if supabase_url:
                                # Save Supabase URL to metadata file (preferred)
                                with open(cdn_metadata_path, 'w') as f:
                                    f.write(supabase_url)
                                logger.info(f"📝 Saved Supabase URL to metadata: {cdn_metadata_path}")
                            else:
                                # Fallback: save CDN URL for reference (will be migrated later)
                                with open(cdn_metadata_path, 'w') as f:
                                    f.write(image_url)
                                logger.info(f"📝 Saved CDN URL reference (will migrate later): {cdn_metadata_path}")
                            
                            return mime_type, width, height, filename
            except Exception as e:
                logger.warning(f"⚠️ Failed to download image from CDN (will retry): {e}")
                # Try to download again with a simpler approach
                try:
                    import aiohttp
                    ssl_context = ssl.create_default_context()
                    ssl_context.check_hostname = False
                    ssl_context.verify_mode = ssl.CERT_NONE
                    connector = aiohttp.TCPConnector(ssl=ssl_context)
                    
                    async with aiohttp.ClientSession(connector=connector) as session:
                        async with session.get(image_url, timeout=aiohttp.ClientTimeout(total=30.0)) as response:
                            if response.status == 200:
                                image_data = await response.read()
                                
                                # Try to get dimensions
                                try:
                                    from PIL import Image
                                    from io import BytesIO
                                    with Image.open(BytesIO(image_data)) as img:
                                        width, height = img.size
                                except:
                                    width, height = 1024, 1024  # Default if can't read
                                
                                # Determine mime type
                                if image_url.endswith('.jpeg') or image_url.endswith('.jpg'):
                                    mime_type = 'image/jpeg'
                                    extension = 'jpg'
                                elif image_url.endswith('.png'):
                                    mime_type = 'image/png'
                                    extension = 'png'
                                elif image_url.endswith('.webp'):
                                    mime_type = 'image/webp'
                                    extension = 'webp'
                                else:
                                    mime_type = 'image/jpeg'
                                    extension = 'jpg'
                                
                                image_id = generate_image_id()
                                filename = f'{image_id}.{extension}'
                                
                                # Save locally
                                file_path = os.path.join(FILES_DIR, filename)
                                with open(file_path, 'wb') as f:
                                    f.write(image_data)
                                
                                logger.info(f"💾 Saved Freepik image locally (retry): {file_path}")
                                
                                # Upload to Supabase
                                try:
                                    from services.storage_service import storage_service
                                    supabase_url = await storage_service.upload_file(
                                        filename,
                                        image_data,
                                        content_type=mime_type,
                                        directory='canvases'
                                    )
                                    logger.info(f"✅ Uploaded Freepik image to Supabase (retry): {supabase_url[:100]}...")
                                except Exception as upload_error:
                                    logger.warning(f"⚠️ Failed to upload to Supabase (retry): {upload_error}")
                                
                                # Save CDN URL reference
                                cdn_metadata_path = os.path.join(FILES_DIR, f'{image_id}.cdn.txt')
                                with open(cdn_metadata_path, 'w') as f:
                                    f.write(image_url)
                                
                                return mime_type, width, height, filename
                except Exception as retry_error:
                    logger.error(f"❌ Failed to download Freepik image after retry: {retry_error}")
                    # Fall through to use default dimensions and save CDN URL only
                    # Background task will handle the upload later
                
                # Last resort: save CDN URL only, background task will upload
                image_id = generate_image_id()
                if image_url.endswith('.jpeg') or image_url.endswith('.jpg'):
                    mime_type = 'image/jpeg'
                    extension = 'jpg'
                    width, height = 1024, 1024
                elif image_url.endswith('.png'):
                    mime_type = 'image/png'
                    extension = 'png'
                    width, height = 1024, 1024
                elif image_url.endswith('.webp'):
                    mime_type = 'image/webp'
                    extension = 'webp'
                    width, height = 1024, 1024
                else:
                    mime_type = 'image/jpeg'
                    extension = 'jpg'
                    width, height = 1024, 1024
                
                filename = f'{image_id}.{extension}'
                cdn_metadata_path = os.path.join(FILES_DIR, f'{image_id}.cdn.txt')
                try:
                    with open(cdn_metadata_path, 'w') as f:
                        f.write(image_url)
                    logger.info(f"📝 Saved CDN URL reference (will upload in background): {cdn_metadata_path}")
                except Exception as write_error:
                    logger.warning(f"⚠️ Failed to save CDN metadata: {write_error}")
                
                logger.warning(f"⚠️ Using CDN URL with default dimensions (background upload will handle Supabase): {width}x{height}")
                return mime_type, width, height, filename
        
        # Fallback: Download and save the image (for non-CDN URLs)
        image_id = generate_image_id()
        try:
            mime_type, width, height, extension = await get_image_info_and_save(
                image_url, os.path.join(FILES_DIR, f'{image_id}'), metadata=metadata
            )
            filename = f'{image_id}.{extension}'
            return mime_type, width, height, filename
        except Exception as download_error:
            logger.error(f"❌ Failed to download image: {download_error}")
            # Last resort: return default values so the process doesn't fail completely
            logger.warning(f"⚠️ Using default dimensions as fallback")
            mime_type = 'image/jpeg'
            extension = 'jpg'
            width, height = 1024, 1024
            filename = f'{image_id}.{extension}'
            return mime_type, width, height, filename

    async def _generate_with_imagen3(
        self,
        prompt: str,
        aspect_ratio: str,
        metadata: Optional[Dict[str, Any]],
    ) -> Tuple[str, int, int, str]:
        """Generate image using Freepik Imagen3"""
        if not self.service.is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        print(f"🎨 Generating image with Freepik Imagen3: {prompt[:100]}...")

        # Map aspect ratio to Freepik format (Imagen3 uses same format as Seedream)
        freepik_aspect_ratio = self._map_aspect_ratio(aspect_ratio)

        # Generate image using unified service
        try:
            result = await self.service.generate_image(
                model='imagen3',
                prompt=prompt,
                num_images=1,
                aspect_ratio=freepik_aspect_ratio,
            )
        except Exception as e:
            error_msg = str(e)
            if "HTTP 429" in error_msg or "free trial usage limit" in error_msg.lower():
                raise Exception(f"Freepik Imagen3 service hit its free trial usage limit (HTTP 429) - meaning it can't generate more images right now. Please try using Google Gemini 2.5 Flash or Imagen 4 instead.")
            else:
                raise e

        result_urls = result.get('result_urls', [])
        if not result_urls:
            raise Exception("No image URLs returned from Freepik Imagen3")

        image_url = result_urls[0]
        print(f"✅ Freepik Imagen3 image generated: {image_url}")

        # Download the image and save it locally with embedded metadata
        mime_type, width, height, filename = await self._download_and_save_image(image_url, metadata)
        
        return mime_type, width, height, filename

    def _map_aspect_ratio(self, aspect_ratio: str) -> str:
        """Map aspect ratio to Freepik Seedream v4 format"""
        mapping = {
            "1:1": "square_1_1",
            "16:9": "widescreen_16_9",
            "9:16": "social_story_9_16",
            "4:3": "classic_4_3",
            "3:4": "traditional_3_4",
            "2:3": "portrait_2_3",
            "3:2": "standard_3_2",
            "4:5": "traditional_3_4",  # Map to closest supported ratio
            "5:4": "classic_4_3",  # Map to closest supported ratio
            "21:9": "widescreen_16_9",  # Map to closest supported ratio
        }
        normalized = aspect_ratio.replace("/", ":").replace(" ", "")
        result = mapping.get(normalized, "square_1_1")
        if result == "square_1_1" and normalized != "1:1":
            print(f"⚠️  Unknown aspect ratio '{aspect_ratio}', defaulting to square_1_1")
        return result

    async def _download_and_save_image(
        self,
        image_url: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, int, int, str]:
        """Download image from URL, embed metadata, and save locally with SSL handling"""
        import uuid
        from services.config_service import FILES_DIR
        
        # Generate unique filename
        file_id = str(uuid.uuid4())[:8]
        base_path = os.path.join(FILES_DIR, file_id)

        # Create SSL context that doesn't verify certificates (for CDN issues)
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE

        # Create connector with custom SSL context
        connector = aiohttp.TCPConnector(ssl=ssl_context)
        
        # Download image with SSL fix
        async with aiohttp.ClientSession(connector=connector) as session:
            try:
                async with session.get(image_url, timeout=aiohttp.ClientTimeout(total=60.0)) as response:
                    if response.status == 200:
                        image_data = await response.read()
                        mime_type, width, height, extension = await get_image_info_and_save(
                            image_data,
                            base_path,
                            metadata=metadata
                        )
                        filename = f"{file_id}.{extension}"
                        print(f"✅ Image saved locally with metadata: {filename}")
                        return mime_type, width, height, filename
                    else:
                        raise Exception(f"Failed to download image: HTTP {response.status}")
            except Exception as e:
                print(f"⚠️ SSL error, trying with different approach: {e}")
                
                # Fallback: try with requests library (which might handle SSL better)
                try:
                    import requests
                    response = requests.get(image_url, verify=False, timeout=60)
                    if response.status_code == 200:
                        mime_type, width, height, extension = await get_image_info_and_save(
                            response.content,
                            base_path,
                            metadata=metadata
                        )
                        filename = f"{file_id}.{extension}"
                        print(f"✅ Image saved locally with metadata (fallback method): {filename}")
                        return mime_type, width, height, filename
                    else:
                        raise Exception(f"Failed to download image (fallback): HTTP {response.status_code}")
                except Exception as fallback_error:
                    raise Exception(f"Failed to download image: {e}. Fallback also failed: {fallback_error}")

    def _persist_cdn_metadata(
        self,
        file_id: str,
        filename: str,
        image_url: str,
        mime_type: str,
        width: int,
        height: int,
        metadata: Optional[Dict[str, Any]],
    ) -> None:
        """Persist metadata for CDN-only assets so downstream consumers stay consistent."""
        metadata_payload: Dict[str, Any] = {}
        if metadata:
            metadata_payload.update(metadata)

        extension = ''
        if '.' in filename:
            extension = filename.split('.')[-1].lower()
        elif '/' not in image_url:
            extension = image_url.split('.')[-1].split('?')[0].lower()
        else:
            # derive extension from mime
            extension_map = {
                'image/png': 'png',
                'image/jpeg': 'jpg',
                'image/jpg': 'jpg',
                'image/webp': 'webp',
                'image/gif': 'gif',
            }
            extension = extension_map.get(mime_type.lower(), '')

        metadata_payload.update(
            {
                "file_id": file_id,
                "filename": filename,
                "extension": extension,
                "cdn_url": image_url,
                "image_width": width,
                "image_height": height,
                "image_mime_type": mime_type,
                "is_cdn_only": True,
                "saved_at": time.time(),
            }
        )

        metadata_path = os.path.join(FILES_DIR, f"{file_id}.metadata.json")
        try:
            with open(metadata_path, "w", encoding="utf-8") as metadata_file:
                json.dump(metadata_payload, metadata_file, ensure_ascii=False, default=str)
            logger.info(f"🧾 Saved CDN metadata JSON: {metadata_path}")
        except Exception as error:
            logger.warning(f"⚠️ Failed to persist CDN metadata JSON for {file_id}: {error}")

    async def _generate_with_gemini(
        self,
        prompt: str,
        aspect_ratio: str,
        input_images: Optional[list[str]],
        metadata: Optional[Dict[str, Any]],
    ) -> Tuple[str, int, int, str]:
        """Generate image using Freepik Gemini 2.5 Flash"""
        if not self.service.is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        print(f"🎨 Generating image with Freepik Gemini 2.5 Flash: {prompt[:100]}...")

        # Generate image using unified service
        result = await self.service.generate_image(
            model='gemini-2-5-flash',
            prompt=prompt,
            reference_images=input_images if input_images else None,
        )

        result_urls = result.get('result_urls', [])
        if not result_urls:
            raise Exception("No image URLs returned from Freepik Gemini 2.5 Flash")

        image_url = result_urls[0]
        print(f"✅ Freepik Gemini 2.5 Flash image generated: {image_url}")

        # Download and save the image
        image_id = generate_image_id()
        mime_type, width, height, extension = await get_image_info_and_save(
            image_url, os.path.join(FILES_DIR, f'{image_id}'), metadata=metadata
        )

        filename = f'{image_id}.{extension}'
        return mime_type, width, height, filename

    def _get_dimensions_from_aspect_ratio(self, aspect_ratio: str) -> Tuple[int, int]:
        """Get width and height from aspect ratio"""
        ratio_map = {
            "square_1_1": (1024, 1024),
            "social_story_9_16": (576, 1024),
            "widescreen_16_9": (1920, 1080),
            "traditional_3_4": (768, 1024),
            "classic_4_3": (1024, 768),
        }
        return ratio_map.get(aspect_ratio, (1024, 1024))

    def get_supported_models(self) -> list[str]:
        """Get list of supported models"""
        return ["imagen3", "gemini-2-5-flash"]

    def get_supported_aspect_ratios(self) -> list[str]:
        """Get list of supported aspect ratios"""
        return [
            "square_1_1",
            "social_story_9_16", 
            "widescreen_16_9",
            "traditional_3_4",
            "classic_4_3"
        ]
    
    async def _upload_to_supabase_background(
        self,
        filename: str,
        file_path: str,
        image_data: bytes,
        mime_type: str,
        image_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Background task to upload image to Supabase Storage and clean up local file
        
        This runs asynchronously after the provider returns, allowing CDN URL to be used immediately
        while permanent storage happens in the background.
        """
        try:
            from services.storage_service import storage_service
            
            # Upload to Supabase Storage
            storage_url = await storage_service.upload_file(
                file_path=filename,
                file_data=image_data,
                content_type=mime_type,
                directory='canvases'
            )
            logger.info(f"✅ Background upload complete: {storage_url[:100]}...")
            
            # Clean up local file after successful upload
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    logger.info(f"🧹 Cleaned up local file: {file_path}")
            except Exception as cleanup_error:
                logger.warning(f"⚠️ Failed to clean up local file {file_path}: {cleanup_error}")
                # Non-critical, continue
            
        except Exception as upload_error:
            logger.warning(f"⚠️ Background Supabase upload failed (local file kept): {upload_error}")
            # Keep local file as fallback if upload fails
