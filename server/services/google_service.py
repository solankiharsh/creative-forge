import asyncio
import aiohttp
from typing import Dict, Any, Optional, List
from utils.http_client import HttpClient
from services.config_service import config_service


class GoogleService:
    """Google API service for both image and video generation"""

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

    async def generate_image(
        self,
        prompt: str,
        model: str = "gemini-2.5-flash-image-preview",
        **kwargs: Any
    ) -> Dict[str, Any]:
        """
        Generate image using Google's Nano Banana model (gemini-2.5-flash-image-preview)
        
        Args:
            prompt: Text prompt for image generation
            model: Model name (default: gemini-2.5-flash-image-preview)
            
        Returns:
            Dict containing result_url
        """
        if not self._is_configured():
            raise ValueError("Google API key is not configured. Please add your API key in settings.")

        # Use the correct endpoint for image generation
        image_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 1024
            }
        }

        async with HttpClient.create_aiohttp() as session:
            async with session.post(
                f"{image_url}?key={self.api_key}",
                headers=self._build_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=60.0)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Extract image URL from response
                    if 'candidates' in data and len(data['candidates']) > 0:
                        candidate = data['candidates'][0]
                        if 'content' in candidate and 'parts' in candidate['content']:
                            for part in candidate['content']['parts']:
                                if 'inlineData' in part and 'data' in part['inlineData']:
                                    # For inline data, we might need to save it as a file
                                    # For now, return the data as base64
                                    image_data = part['inlineData']['data']
                                    print(f"✅ Google Nano Banana image generated successfully")
                                    return {"result_url": f"data:image/png;base64,{image_data}"}
                    
                    # If we get here, the response structure is unexpected
                    print(f"⚠️ Unexpected response structure: {data}")
                    raise Exception(f"Unexpected response structure from Google Nano Banana: {data}")
                    
                else:
                    error_text = await response.text()
                    raise Exception(f"Failed to generate Google Nano Banana image: HTTP {response.status} - {error_text}")

    async def generate_video(
        self,
        prompt: str,
        model: str = "veo-3.0-generate-preview",
        **kwargs: Any
    ) -> Dict[str, Any]:
        """
        Generate video using Google's Veo3 model
        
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
        
        # Use the correct payload structure for Google's Veo3 API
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

    def is_configured(self) -> bool:
        """
        Check if the service is correctly configured
        """
        return self._is_configured()
