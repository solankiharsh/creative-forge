import os
import traceback
import base64
from typing import Optional, Any, Dict
import httpx
from .image_base_provider import ImageProviderBase
from ..utils.image_utils import get_image_info_and_save, generate_image_id
from services.config_service import FILES_DIR
from services.config_service import config_service


class GoogleImageProvider(ImageProviderBase):
    """Google image generation provider implementation - supports both Imagen 4 and Nano Banana"""

    async def generate(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str = "1:1",
        input_images: Optional[list[str]] = None,
        **kwargs: Any,
    ) -> tuple[str, int, int, str]:
        """
        Generate image using Google API (Imagen 4 or Nano Banana)

        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
        """

        config = config_service.app_config.get('google', {})
        self.api_key = str(config.get("api_key", ""))

        if not self.api_key:
            raise ValueError("Google API key is not configured")

        # Determine which model to use and set appropriate URL
        if model == "nano-banana" or "nano" in model.lower() or "banana" in model.lower():
            # Use Nano Banana (gemini-2.5-flash-image-preview)
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image-preview:generateContent?key={self.api_key}"
            return await self._generate_nano_banana(prompt, aspect_ratio, url, input_images=input_images, **kwargs)
        else:
            # Use Imagen 4 (default)
            base_url = str(config.get("url", ""))
            if not base_url:
                raise ValueError("Google API URL is not configured")
            url = f"{base_url}?key={self.api_key}"
            return await self._generate_imagen4(prompt, aspect_ratio, url, **kwargs)

    async def _generate_nano_banana(
        self,
        prompt: str,
        aspect_ratio: str,
        url: str,
        input_images: Optional[list[str]] = None,
        **kwargs: Any,
    ) -> tuple[str, int, int, str]:
        """Generate or edit image using Nano Banana (gemini-2.5-flash-image-preview)"""
        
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
            width_str, height_str = size.split('x')
            width = int(width_str)
            height = int(height_str)

            # Prepare the request payload for Nano Banana
            parts = [{"text": prompt}]
            
            # Add input images if provided
            if input_images and len(input_images) > 0:
                print(f"🍌 Processing {len(input_images)} input images for Nano Banana editing")
                for input_image in input_images:
                    if input_image.startswith('data:image/'):
                        # It's already a base64 data URL
                        mime_type, base64_data = input_image.split(',', 1)
                        # Extract just the MIME type without the data: prefix and ;base64 suffix
                        clean_mime_type = mime_type.split(':')[1].split(';')[0]
                        parts.append({
                            "inlineData": {
                                "mimeType": clean_mime_type,
                                "data": base64_data
                            }
                        })
                    else:
                        print(f"🍌 Warning: Input image {input_image} is not in expected base64 format")

            payload = {
                "contents": [
                    {
                        "parts": parts
                    }
                ],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 1024
                }
            }

            print(f"🍌 Nano Banana API request: {url}")
            print(f"🍌 Model: gemini-2.5-flash-image-preview, Prompt: {prompt[:100]}...")
            if input_images:
                print(f"🍌 Input images: {len(input_images)} images provided for editing")

            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.post(
                    url, json=payload, headers={"Content-Type": "application/json"}
                )

                if response.status_code != 200:
                    error_text = response.text
                    error_msg = f"HTTP {response.status_code}: {error_text}"
                    print(f'🍌 Nano Banana API error: {error_msg}')
                    raise Exception(f'Image generation failed: {error_msg}')

                # Parse the response
                json_data = response.json()
                print('🍌 Nano Banana API response received')

                # Extract image data from Nano Banana response format
                if 'candidates' in json_data and len(json_data['candidates']) > 0:
                    candidate = json_data['candidates'][0]
                    if 'content' in candidate and 'parts' in candidate['content']:
                        for part in candidate['content']['parts']:
                            if 'inlineData' in part and 'data' in part['inlineData']:
                                image_b64 = part['inlineData']['data']
                                image_id = generate_image_id()
                                mime_type, width, height, extension = (
                                    await get_image_info_and_save(
                                        image_b64,
                                        os.path.join(FILES_DIR, f'{image_id}'),
                                        is_b64=True,
                                    )
                                )
                                filename = f'{image_id}.{extension}'
                                return mime_type, width, height, filename

                raise Exception("No image data found in Nano Banana API response")

        except Exception as e:
            print('Error generating image with Nano Banana:', e)
            traceback.print_exc()
            raise e


    async def _generate_imagen4(
        self,
        prompt: str,
        aspect_ratio: str,
        url: str,
        **kwargs: Any,
    ) -> tuple[str, int, int, str]:
        """Generate image using Imagen 4"""
        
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
            width_str, height_str = size.split('x')
            width = int(width_str)
            height = int(height_str)

            # Prepare the request payload for Google Imagen 4
            payload = {
                "instances": [
                    {
                        "prompt": prompt,
                        "sampleImageSize": size,
                        "sampleCount": kwargs.get("num_images", 1),
                    }
                ]
            }

            print(f"🦄 Google Imagen 4 API request: {url}")
            print(f"🦄 Model: imagen-4, Prompt: {prompt[:100]}...")

            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.post(
                    url, json=payload, headers={"Content-Type": "application/json"}
                )

                if response.status_code != 200:
                    error_text = response.text
                    error_msg = f"HTTP {response.status_code}: {error_text}"
                    print(f'🦄 Google API error: {error_msg}')
                    raise Exception(f'Image generation failed: {error_msg}')

                # Parse the response
                json_data = response.json()
                print('🦄 Google API response received')

                # Extract image data from Google's response format
                if 'predictions' in json_data and len(json_data['predictions']) > 0:
                    prediction = json_data['predictions'][0]

                    # Google Imagen 4 returns base64 encoded images
                    if 'bytesBase64Encoded' in prediction:
                        image_b64 = prediction['bytesBase64Encoded']
                        image_id = generate_image_id()
                        mime_type, width, height, extension = (
                            await get_image_info_and_save(
                                image_b64,
                                os.path.join(FILES_DIR, f'{image_id}'),
                                is_b64=True,
                            )
                        )
                    else:
                        raise Exception("No image data found in Google API response")
                else:
                    raise Exception("No predictions found in Google API response")

                filename = f'{image_id}.{extension}'
                return mime_type, width, height, filename

        except Exception as e:
            print('Error generating image with Google Imagen 4:', e)
            traceback.print_exc()
            raise e
