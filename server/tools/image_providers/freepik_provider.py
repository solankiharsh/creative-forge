"""
Freepik Image Provider - Supports Imagen3 and Seedream v4
Handles image generation using Freepik APIs with SSL certificate fix
"""

import os
import aiohttp
import asyncio
import ssl
from typing import Dict, Any, Optional, Tuple
from .image_base_provider import ImageProviderBase
from services.freepik_image_service import FreepikImageService
from services.freepik_seedream_service import FreepikSeedreamService
from ..utils.image_utils import get_image_info_and_save, generate_image_id
from services.config_service import FILES_DIR


class FreepikImageProvider(ImageProviderBase):
    """Freepik image generation provider - supports Imagen3, Seedream v4, and Gemini 2.5 Flash"""

    def __init__(self):
        super().__init__()
        self.imagen_service = FreepikImageService()
        self.seedream_service = FreepikSeedreamService()
        from services.freepik_gemini_service import FreepikGeminiService
        self.gemini_service = FreepikGeminiService()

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
        if not self.seedream_service.is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        print(f"🎨 Generating image with Freepik Seedream v4: {prompt[:100]}...")

        # Map aspect ratio to Freepik format
        freepik_aspect_ratio = self._map_aspect_ratio(aspect_ratio)

        # Generate image using Seedream service
        try:
            result = await self.seedream_service.generate_image(
                prompt=prompt,
                aspect_ratio=freepik_aspect_ratio,
                guidance_scale=2.5,
                seed=None,
                reference_images=input_images if input_images else None,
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

        # Download and save the image
        image_id = generate_image_id()
        mime_type, width, height, extension = await get_image_info_and_save(
            image_url, os.path.join(FILES_DIR, f'{image_id}'), metadata=metadata
        )

        filename = f'{image_id}.{extension}'
        return mime_type, width, height, filename

    async def _generate_with_imagen3(
        self,
        prompt: str,
        aspect_ratio: str,
        metadata: Optional[Dict[str, Any]],
    ) -> Tuple[str, int, int, str]:
        """Generate image using Freepik Imagen3"""
        if not self.imagen_service.is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        print(f"🎨 Generating image with Freepik Imagen3: {prompt[:100]}...")

        # Generate image using Imagen service
        try:
            result = await self.imagen_service.generate_image(
                prompt=prompt,
                num_images=1,
                aspect_ratio=aspect_ratio,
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

        # Download the image and save it locally
        filename = await self._download_and_save_image(image_url, metadata)
        
        # For now, assume standard dimensions based on aspect ratio
        width, height = self._get_dimensions_from_aspect_ratio(aspect_ratio)
        
        return "image/png", width, height, filename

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

    async def _download_and_save_image(self, image_url: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Download image from URL and save it locally - FIXED VERSION with SSL handling"""
        import uuid
        from services.config_service import FILES_DIR
        
        # Generate unique filename
        file_id = str(uuid.uuid4())[:8]
        filename = f"{file_id}.png"
        filepath = os.path.join(FILES_DIR, filename)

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
                        
                        # Save to local file
                        with open(filepath, 'wb') as f:
                            f.write(image_data)
                        
                        print(f"✅ Image saved locally: {filename}")
                        return filename
                    else:
                        raise Exception(f"Failed to download image: HTTP {response.status}")
            except Exception as e:
                print(f"⚠️ SSL error, trying with different approach: {e}")
                
                # Fallback: try with requests library (which might handle SSL better)
                try:
                    import requests
                    response = requests.get(image_url, verify=False, timeout=60)
                    if response.status_code == 200:
                        with open(filepath, 'wb') as f:
                            f.write(response.content)
                        print(f"✅ Image saved locally (fallback method): {filename}")
                        return filename
                    else:
                        raise Exception(f"Failed to download image (fallback): HTTP {response.status_code}")
                except Exception as fallback_error:
                    raise Exception(f"Failed to download image: {e}. Fallback also failed: {fallback_error}")

    async def _generate_with_gemini(
        self,
        prompt: str,
        aspect_ratio: str,
        input_images: Optional[list[str]],
        metadata: Optional[Dict[str, Any]],
    ) -> Tuple[str, int, int, str]:
        """Generate image using Freepik Gemini 2.5 Flash"""
        if not self.gemini_service.is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        print(f"🎨 Generating image with Freepik Gemini 2.5 Flash: {prompt[:100]}...")

        # Map aspect ratio to Freepik format (Gemini uses same format as Seedream)
        freepik_aspect_ratio = self._map_aspect_ratio(aspect_ratio)

        # Generate image using Gemini service
        result = await self.gemini_service.generate_image(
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
