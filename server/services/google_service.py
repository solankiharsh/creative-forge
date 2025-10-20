import asyncio
import aiohttp
from typing import Dict, Any, Optional, List
from utils.http_client import HttpClient
from services.config_service import config_service


class GoogleService:
    """Google API service for video generation - FIXED VERSION"""

    def __init__(self):
        """Initialize Google service"""
        config = config_service.app_config.get('google', {})
        self.api_url = str(config.get("url", "")).rstrip("/")
        self.api_key = str(config.get("api_key", ""))

        if not self.api_url:
            raise ValueError("Google API URL is not configured")
        if not self.api_key:
            raise ValueError("Google API key is not configured")

        print(f"✅ Google service initialized with API URL: {self.api_url}")

    def _is_configured(self) -> bool:
        """Check if Google API is configured"""
        return bool(self.api_url and self.api_key)

    def _build_headers(self) -> Dict[str, str]:
        """Build request headers"""
        return {
            "Content-Type": "application/json",
        }

    async def generate_video(
        self,
        prompt: str,
        model: str = "veo-3.0-generate-preview",
        **kwargs: Any
    ) -> Dict[str, Any]:
        """
        Generate video using Google's Veo3 model - FIXED VERSION
        
        Args:
            prompt: Text prompt for video generation
            model: Model name (default: veo-3.0-generate-preview)
            
        Returns:
            Dict containing result_url
        """
        if not self._is_configured():
            raise ValueError("Google API key is not configured. Please add your API key in settings.")

        # For Google's Veo3, we need to use the specific endpoint
        # The URL in config is for Imagen, but Veo3 uses a different endpoint
        veo3_url = "https://generativelanguage.googleapis.com/v1beta/models/veo-3.0-generate-preview:predict"
        
        # FIXED: Use the correct payload structure for Google's Veo3 API
        payload = {
            "instances": [
                {
                    "prompt": prompt
                }
            ],
            "parameters": {
                "sampleCount": 1,
                "aspectRatio": "16:9",
                "duration": "5s"
            }
        }

        async with HttpClient.create_aiohttp() as session:
            async with session.post(
                f"{veo3_url}?key={self.api_key}",
                headers=self._build_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=300.0)  # 5 minutes timeout
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Google's response structure for Veo3
                    if 'predictions' in data and len(data['predictions']) > 0:
                        prediction = data['predictions'][0]
                        if 'video_url' in prediction:
                            video_url = prediction['video_url']
                            print(f"✅ Google Veo3 video generated successfully: {video_url}")
                            return {"result_url": video_url}
                        elif 'content' in prediction:
                            # Sometimes the video URL is in content
                            content = prediction['content']
                            if isinstance(content, str) and content.startswith('http'):
                                print(f"✅ Google Veo3 video generated successfully: {content}")
                                return {"result_url": content}
                    
                    # If we get here, the response structure is unexpected
                    print(f"⚠️ Unexpected response structure: {data}")
                    raise Exception(f"Unexpected response structure from Google Veo3: {data}")
                    
                else:
                    error_text = await response.text()
                    raise Exception(f"Failed to generate Google Veo3 video: HTTP {response.status} - {error_text}")

    async def generate_image_gemini(
        self,
        prompt: str,
        reference_images: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Generate image using Google's Gemini 2.5 Flash Image Preview
        
        Args:
            prompt: Text prompt for image generation
            reference_images: Optional list of reference images (base64 or URLs)
            
        Returns:
            Dict containing result_url with the generated image URL
            
        Raises:
            ValueError: If API not configured
            Exception: If generation fails
        """
        if not self._is_configured():
            raise ValueError("Google API key is not configured. Please add your API key in settings.")

        # Gemini 2.5 Flash Image Preview endpoint
        gemini_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image-preview:predict"
        
        # Build payload following Google's API format
        instance = {"prompt": prompt}
        
        # Add reference images if provided
        if reference_images and len(reference_images) > 0:
            instance["reference_images"] = reference_images
        
        payload = {
            "instances": [instance],
            "parameters": {
                "sampleCount": 1,
            }
        }

        print(f"🎨 Generating image with Google Gemini 2.5 Flash: {prompt[:100]}...")
        if reference_images:
            print(f"   With {len(reference_images)} reference image(s)")

        async with HttpClient.create_aiohttp() as session:
            async with session.post(
                f"{gemini_url}?key={self.api_key}",
                headers=self._build_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=120.0)  # 2 minutes timeout
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Google's response structure for Gemini
                    if 'predictions' in data and len(data['predictions']) > 0:
                        prediction = data['predictions'][0]
                        
                        # Try different possible response fields
                        image_url = None
                        if 'image_url' in prediction:
                            image_url = prediction['image_url']
                        elif 'content' in prediction:
                            content = prediction['content']
                            if isinstance(content, str) and content.startswith('http'):
                                image_url = content
                        elif 'imageUrl' in prediction:
                            image_url = prediction['imageUrl']
                        
                        if image_url:
                            print(f"✅ Google Gemini 2.5 Flash image generated successfully")
                            return {"result_url": image_url}
                    
                    # If we get here, the response structure is unexpected
                    print(f"⚠️ Unexpected response structure: {data}")
                    raise Exception(f"Unexpected response structure from Google Gemini: {data}")
                    
                else:
                    error_text = await response.text()
                    print(f"❌ Google Gemini image generation failed: HTTP {response.status}")
                    raise Exception(f"Failed to generate Google Gemini image: HTTP {response.status} - {error_text}")

    def is_configured(self) -> bool:
        """
        Check if the service is correctly configured
        """
        return self._is_configured()
