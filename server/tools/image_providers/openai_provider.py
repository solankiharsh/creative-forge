"""
OpenAI Image Provider - FINAL VERSION
Handles image generation and editing using OpenAI API with proper MIME type handling and lazy initialization
"""

import os
import base64
from typing import Dict, Any, Optional, Tuple
from .image_base_provider import ImageProviderBase
from services.config_service import FILES_DIR, config_service
from tools.utils.image_utils import get_image_info_and_save, generate_image_id
import io


class OpenAIImageProvider(ImageProviderBase):
    """OpenAI image generation provider - FINAL VERSION"""

    def __init__(self):
        super().__init__()
        self.client = None  # Lazy initialization

    def _get_client(self):
        """Get OpenAI client with lazy initialization"""
        if self.client is None:
            from openai import OpenAI
            # Get API key from config service
            config = config_service.app_config.get('openai', {})
            api_key = str(config.get("api_key", ""))
            base_url = str(config.get("url", ""))
            
            if not api_key:
                raise ValueError("OpenAI API key is not configured")
            
            self.client = OpenAI(api_key=api_key, base_url=base_url or None)
        return self.client

    async def generate(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str = "1:1",
        input_images: Optional[list[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> Tuple[str, int, int, str]:
        """
        Generate or edit image using OpenAI API
        
        Returns:
            Tuple of (mime_type, width, height, filename)
        """
        try:
            # Remove openai/ prefix if present
            model = model.replace('openai/', '')
            client = self._get_client()

            # Determine if this is an edit operation or generation
            if input_images and len(input_images) > 0:
                # Image editing mode
                input_image_data = input_images[0]

                # Check if input_image_data is a base64 data URL
                if input_image_data.startswith('data:image/'):
                    # It's a base64 data URL - extract the base64 data and MIME type
                    mime_type, base64_data = input_image_data.split(',', 1)
                    image_data = base64.b64decode(base64_data)

                    # Create a proper file-like object with correct MIME type
                    image_file = self._create_file_like_object(image_data, mime_type)

                    result = client.images.edit(
                        model=model,
                        image=image_file,
                        prompt=prompt,
                        n=kwargs.get("num_images", 1),
                    )
                elif input_image_data.startswith('http://') or input_image_data.startswith('https://'):
                    # It's a URL (Supabase or external) - download and convert to base64
                    # OpenAI's API can timeout when downloading from external URLs, so we download it ourselves
                    import httpx
                    from utils.logger_config import logger
                    
                    logger.info(f"📥 Downloading image from URL for OpenAI edit: {input_image_data[:100]}...")
                    try:
                        async with httpx.AsyncClient(timeout=30.0) as http_client:
                            response = await http_client.get(input_image_data)
                            response.raise_for_status()
                            image_data = response.content
                            
                            # Determine MIME type from Content-Type header or URL
                            content_type = response.headers.get('content-type', 'image/png')
                            if not content_type.startswith('image/'):
                                # Try to infer from URL
                                if input_image_data.endswith('.jpg') or input_image_data.endswith('.jpeg'):
                                    content_type = 'image/jpeg'
                                elif input_image_data.endswith('.png'):
                                    content_type = 'image/png'
                                else:
                                    content_type = 'image/png'
                            
                            # Create file-like object
                            image_file = self._create_file_like_object(image_data, content_type)
                            
                            result = client.images.edit(
                                model=model,
                                image=image_file,
                                prompt=prompt,
                                n=kwargs.get("num_images", 1),
                            )
                            logger.info(f"✅ Successfully downloaded and edited image from URL")
                    except Exception as e:
                        logger.error(f"❌ Failed to download image from URL for OpenAI edit: {e}")
                        raise ValueError(f"Failed to download image from URL: {e}")
                else:
                    # It's a file path - use the original logic
                    full_path = os.path.join(FILES_DIR, input_image_data)
                    if not os.path.exists(full_path):
                        raise FileNotFoundError(f"Image file not found: {full_path}")
                    with open(full_path, 'rb') as image_file:
                        result = client.images.edit(
                            model=model,
                            image=image_file,
                            prompt=prompt,
                            n=kwargs.get("num_images", 1),
                        )
            else:
                # Image generation mode
                # Map aspect ratio to size
                size_map = {
                    "1:1": "1024x1024",
                    "16:9": "1536x1024",
                    "4:3": "1024x1024",
                    "3:4": "1024x1536",
                    "9:16": "1024x1536",
                    "2:3": "1024x1536",  # Map to closest supported
                    "3:2": "1536x1024",  # Map to closest supported
                    "4:5": "1024x1536",  # Map to closest supported
                    "5:4": "1536x1024",  # Map to closest supported
                    "21:9": "1536x1024",  # Map to closest supported (ultra-wide)
                }
                size = size_map.get(aspect_ratio, "1024x1024")

                result = client.images.generate(
                    model=model,
                    prompt=prompt,
                    size=size,
                    n=kwargs.get("num_images", 1),
                    quality=kwargs.get("quality", "high"),
                )

            # Process the result
            if result.data and len(result.data) > 0:
                image_data = result.data[0]
                image_id = generate_image_id()

                # Get metadata from kwargs to pass to get_image_info_and_save
                metadata = kwargs.get('metadata', {})
                
                # Check if we have a URL or base64 data
                if image_data.url:
                    # Download and save the image using URL
                    mime_type, width, height, extension = await get_image_info_and_save(
                        image_data.url,
                        os.path.join(FILES_DIR, f'{image_id}'),
                        is_b64=False,
                        metadata=metadata,
                    )
                elif image_data.b64_json:
                    # Save base64 data directly
                    image_bytes = base64.b64decode(image_data.b64_json)
                    mime_type, width, height, extension = await get_image_info_and_save(
                        image_bytes,
                        os.path.join(FILES_DIR, f'{image_id}'),
                        is_b64=False,  # Already decoded to binary data
                        metadata=metadata,
                    )
                else:
                    raise Exception("No image data (URL or base64) returned from OpenAI")

                filename = f'{image_id}.{extension}'
                return mime_type, width, height, filename
            else:
                raise Exception("No image data returned from OpenAI")

        except Exception as e:
            print(f"Error in OpenAI image generation: {e}")
            raise e

    def _create_file_like_object(self, image_data: bytes, mime_type: str):
        """Create a proper file-like object with correct MIME type"""
        # Create a BytesIO object
        image_file = io.BytesIO(image_data)
        
        # Set the name attribute to help with MIME type detection
        if 'png' in mime_type:
            image_file.name = 'image.png'
        elif 'jpeg' in mime_type or 'jpg' in mime_type:
            image_file.name = 'image.jpg'
        elif 'webp' in mime_type:
            image_file.name = 'image.webp'
        else:
            # Default to PNG if we can't determine
            image_file.name = 'image.png'
        
        return image_file

    def _get_dimensions_from_size(self, size: str) -> Tuple[int, int]:
        """Get width and height from size string"""
        size_map = {
            "1024x1024": (1024, 1024),
            "1792x1024": (1792, 1024),
            "1024x1792": (1024, 1792),
        }
        return size_map.get(size, (1024, 1024))

    def get_supported_models(self) -> list[str]:
        """Get list of supported models"""
        return ["dall-e-3", "dall-e-2"]

    def get_supported_aspect_ratios(self) -> list[str]:
        """Get list of supported aspect ratios"""
        return ["1:1", "16:9", "9:16", "4:3", "3:4", "2:3", "3:2", "4:5", "5:4", "21:9"]
