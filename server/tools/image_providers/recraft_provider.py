import os
import traceback
import base64
from typing import Optional, Any, Dict
import httpx
from .image_base_provider import ImageProviderBase
from ..utils.image_utils import get_image_info_and_save, generate_image_id
from services.config_service import FILES_DIR
from services.config_service import config_service


class RecraftImageProvider(ImageProviderBase):
    """Recraft image generation provider implementation"""

    async def generate(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str = "1:1",
        input_images: Optional[list[str]] = None,
        **kwargs: Any,
    ) -> tuple[str, int, int, str]:
        """
        Generate image using Recraft API

        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
        """

        config = config_service.app_config.get('recraft', {})
        self.api_key = str(config.get("api_key", ""))
        self.base_url = str(config.get("url", ""))

        if not self.api_key:
            raise ValueError("Recraft API key is not configured")

        if not self.base_url:
            raise ValueError("Recraft API URL is not configured")

        try:
            # Map aspect ratio to size
            size_map = {
                "1:1": "1024x1024",
                "16:9": "1792x1024",
                "9:16": "1024x1792",
                "4:3": "1024x768",
                "3:4": "768x1024",
            }
            size = size_map.get(aspect_ratio, "1024x1024")

            # Extract width and height from size
            width_str, height_str = size.split('x')
            width = int(width_str)
            height = int(height_str)

            # Prepare the request payload for Recraft API
            payload = {
                "prompt": prompt,
                "width": width,
                "height": height,
                "num_images": kwargs.get("num_images", 1),
                "model": "recraft-v3",
            }

            # Add input images if provided
            if input_images and len(input_images) > 0:
                payload["input_image"] = input_images[0]

            url = f"{self.base_url}/generations"

            print(f"🦄 Recraft API request: {url}")
            print(f"🦄 Model: {model}, Prompt: {prompt[:100]}...")

            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                )

                if response.status_code != 200:
                    error_text = response.text
                    error_msg = f"HTTP {response.status_code}: {error_text}"
                    print(f'🦄 Recraft API error: {error_msg}')
                    raise Exception(f'Image generation failed: {error_msg}')

                # Parse the response
                json_data = response.json()
                print('🦄 Recraft API response received')

                # Extract image data from Recraft's response format
                if 'data' in json_data and len(json_data['data']) > 0:
                    image_data = json_data['data'][0]

                    # Recraft returns image URLs
                    if 'url' in image_data:
                        image_url = image_data['url']
                        image_id = generate_image_id()
                        mime_type, width, height, extension = (
                            await get_image_info_and_save(
                                image_url, os.path.join(FILES_DIR, f'{image_id}')
                            )
                        )
                    else:
                        raise Exception("No image URL found in Recraft API response")
                else:
                    raise Exception("No image data found in Recraft API response")

                filename = f'{image_id}.{extension}'
                return mime_type, width, height, filename

        except Exception as e:
            print('Error generating image with Recraft:', e)
            traceback.print_exc()
            raise e
