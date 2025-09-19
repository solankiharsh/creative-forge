"""
OpenAI Image Provider - FIXED VERSION 2
Handles image generation and editing using OpenAI API with proper MIME type handling
"""

import os
import base64
from typing import Dict, Any, Optional, Tuple
from .image_base_provider import ImageProviderBase
from services.config_service import FILES_DIR
from tools.utils.image_utils import get_image_info_and_save, generate_image_id
import io


class OpenAIImageProvider(ImageProviderBase):
    """OpenAI image generation provider - FIXED VERSION 2"""

    def __init__(self):
        super().__init__()
        from openai import OpenAI
        self.client = OpenAI()

    async def generate(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str = "1:1",
        input_images: Optional[list[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, int, int, str]:
        """
        Generate or edit image using OpenAI API
        
        Returns:
            Tuple of (mime_type, width, height, filename)
        """
        try:
            # Remove openai/ prefix if present
            model = model.replace('openai/', '')

            # Determine if this is an edit operation or generation
            if input_images and len(input_images) > 0:
                # Image editing mode
                input_image_data = input_images[0]

                # Check if input_image_data is a base64 data URL or a file path
                if input_image_data.startswith('data:image/'):
                    # It's a base64 data URL - extract the base64 data and MIME type
                    mime_type, base64_data = input_image_data.split(',', 1)
                    image_data = base64.b64decode(base64_data)

                    # Create a proper file-like object with correct MIME type
                    image_file = self._create_file_like_object(image_data, mime_type)

                    result = self.client.images.edit(
                        model=model,
                        image=image_file,
                        prompt=prompt,
                        n=kwargs.get("num_images", 1),
                    )
                else:
                    # It's a file path - use the original logic
                    full_path = os.path.join(FILES_DIR, input_image_data)
                    with open(full_path, 'rb') as image_file:
                        result = self.client.images.edit(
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
                    "16:9": "1792x1024",
                    "4:3": "1024x1024",
                    "3:4": "1024x1024",
                    "9:16": "1024x1024",
                }
                size = size_map.get(aspect_ratio, "1024x1024")

                result = self.client.images.generate(
                    model=model,
                    prompt=prompt,
                    size=size,
                    n=kwargs.get("num_images", 1),
                    quality=kwargs.get("quality", "standard"),
                )

            # Process the result
            if result.data and len(result.data) > 0:
                image_url = result.data[0].url
                image_id = generate_image_id()

                # Download and save the image using the correct function
                mime_type, width, height, extension = await get_image_info_and_save(
                    image_url,
                    os.path.join(FILES_DIR, f'{image_id}'),
                    is_b64=False,
                )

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
        return ["1:1", "16:9", "4:3", "3:4", "9:16"]
