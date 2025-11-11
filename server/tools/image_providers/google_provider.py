import os
import traceback
import base64
from typing import Optional, Any, Dict
import httpx
from .image_base_provider import ImageProviderBase
from ..utils.image_utils import get_image_info_and_save, generate_image_id
from services.config_service import FILES_DIR
from services.config_service import config_service
from utils.logger_config import logger


class GoogleImageProvider(ImageProviderBase):
    """Google image generation provider - supports Imagen 4 and Gemini 2.5 Flash"""

    async def generate(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str = "1:1",
        input_images: Optional[list[str]] = None,
        **kwargs: Any,
    ) -> tuple[str, int, int, str]:
        """
        Generate image using Google API (Imagen 4 or Gemini 2.5 Flash)
        
        Routes to appropriate method based on model:
        - 'gemini-2-5-flash-image-preview' -> Gemini 2.5 Flash
        - other models -> Imagen 4

        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
        """
        # Route to appropriate generation method
        if 'gemini' in model.lower():
            return await self._generate_with_gemini(prompt, aspect_ratio, input_images, kwargs)
        else:
            return await self._generate_with_imagen4(prompt, model, aspect_ratio, input_images, kwargs)

    async def _generate_with_imagen4(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str,
        input_images: Optional[list[str]],
        kwargs: Dict[str, Any],
    ) -> tuple[str, int, int, str]:
        """
        Generate image using Google Imagen 4 API

        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
        """

        config = config_service.app_config.get('google', {})
        
        # Check if this is template generation by looking at metadata
        metadata = kwargs.get('metadata', {})
        is_template = 'template_metadata' in str(metadata) or metadata.get('is_template', False)
        
        # Use template-specific API key if available and this is template generation
        if is_template and 'template_api_key' in config:
            self.api_key = str(config.get("template_api_key", ""))
        else:
            self.api_key = str(config.get("api_key", ""))
        
        self.base_url = str(config.get("url", ""))

        if not self.api_key:
            raise ValueError("Google API key is not configured")

        if not self.base_url:
            raise ValueError("Google API URL is not configured")

        try:
            # Map aspect ratio to size (pixel dimensions) - matching partners-toolkit format
            size_map = {
                "1:1": "1024x1024",
                "16:9": "1792x1024",
                "9:16": "1024x1792",
                "4:3": "1024x768",
                "3:4": "768x1024",
                "2:3": "768x1024",  # Map to closest supported
                "3:2": "1024x768",  # Map to closest supported
                "4:5": "768x1024",  # Map to closest supported
                "5:4": "1024x768",  # Map to closest supported
                "21:9": "1792x1024",  # Map to closest supported (ultra-wide)
            }
            size = size_map.get(aspect_ratio, "1024x1024")

            # Extract width and height from size
            width_str, height_str = size.split('x')
            width = int(width_str)
            height = int(height_str)

            # Prepare the request payload for Google Imagen 4
            # Format matches partners-toolkit: sampleImageSize and sampleCount inside instances
            payload = {
                "instances": [
                    {
                        "prompt": prompt,
                        "sampleImageSize": size,
                        "sampleCount": kwargs.get("num_images", 1),
                    }
                ]
            }

            # Construct the full API endpoint URL with model path
            # Check if base_url already contains the model path (from env var GOOGLE_API_URL)
            base_url_clean = self.base_url.rstrip('/')
            
            # Check if base_url already includes the model endpoint path
            if '/models/' in base_url_clean and ':predict' in base_url_clean:
                # base_url already contains the full endpoint (e.g., from GOOGLE_API_URL env var)
                url = f"{base_url_clean}?key={self.api_key}"
            else:
                # base_url is just the base (e.g., https://generativelanguage.googleapis.com/v1beta)
                # Need to append the model path
                endpoint_url = f"{base_url_clean}/models/{model}:predict"
                url = f"{endpoint_url}?key={self.api_key}"

            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.post(
                    url, json=payload, headers={"Content-Type": "application/json"}
                )

                if response.status_code != 200:
                    error_text = response.text
                    error_msg = f"HTTP {response.status_code}: {error_text}"
                    logger.error(f'🦄 Google API error: {error_msg}')
                    logger.error(f'🦄 Request URL was: {url}')
                    logger.error(f'🦄 Payload was: {payload}')
                    raise Exception(f'Image generation failed: {error_msg}')

                # Parse the response
                json_data = response.json()

                # Extract image data from Google's response format
                if 'predictions' in json_data and len(json_data['predictions']) > 0:
                    prediction = json_data['predictions'][0]

                    # Get metadata from kwargs to pass to get_image_info_and_save
                    metadata = kwargs.get('metadata', {})
                    
                    # Google Imagen 4 returns base64 encoded images
                    if 'bytesBase64Encoded' in prediction:
                        image_b64 = prediction['bytesBase64Encoded']
                        image_id = generate_image_id()
                        mime_type, width, height, extension = (
                            await get_image_info_and_save(
                                image_b64,
                                os.path.join(FILES_DIR, f'{image_id}'),
                                is_b64=True,
                                metadata=metadata,
                            )
                        )
                    else:
                        raise Exception("No image data found in Google API response")
                else:
                    # Log full response for debugging
                    logger.error(f"🦄 ERROR: Full Google API response: {json_data}")
                    logger.error(f"🦄 ERROR: Prompt used: {prompt[:200]}...")
                    raise Exception("No predictions found in Google API response")

                filename = f'{image_id}.{extension}'
                return mime_type, width, height, filename

        except Exception as e:
            logger.error(f'Error generating image with Google Imagen 4: {e}')
            logger.exception("Full exception details:")
            raise e

    async def _generate_with_gemini(
        self,
        prompt: str,
        aspect_ratio: str,
        input_images: Optional[list[str]],
        kwargs: Dict[str, Any],
    ) -> tuple[str, int, int, str]:
        """
        Generate image using Google Gemini 2.5 Flash API
        
        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
        """
        from services.google_service import GoogleService
        
        try:
            google_service = GoogleService()
            
            # Generate image using Gemini
            result = await google_service.generate_image_gemini(
                prompt=prompt,
                reference_images=input_images,
            )
            
            image_url = result.get('result_url')
            if not image_url:
                raise Exception("No image URL returned from Google Gemini 2.5 Flash")
            
            
            # Download and save the image
            image_id = generate_image_id()
            metadata = kwargs.get('metadata', {})
            mime_type, width, height, extension = await get_image_info_and_save(
                image_url, os.path.join(FILES_DIR, f'{image_id}'), metadata=metadata
            )
            
            filename = f'{image_id}.{extension}'
            return mime_type, width, height, filename
            
        except Exception as e:
            logger.error(f'Error generating image with Google Gemini 2.5 Flash: {e}')
            logger.exception("Full exception details:")
            raise e
