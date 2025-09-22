import asyncio
import aiohttp
from typing import Dict, Any, Optional, List
from utils.http_client import HttpClient
from services.config_service import config_service


class FreepikImageService:
    """Freepik API service for image generation using Imagen3 - FIXED VERSION"""

    def __init__(self):
        """Initialize Freepik image service with lazy config loading"""
        self.api_url = None
        self.api_token = None
        self._config_loaded = False

    def _ensure_config_loaded(self):
        """Ensure configuration is loaded"""
        if not self._config_loaded:
            config = config_service.app_config.get('freepik', {})
            self.api_url = str(config.get("url", "https://api.freepik.com")).rstrip("/")
            self.api_token = str(config.get("api_key", ""))
            self._config_loaded = True
            
            if self.api_token:
                print(f"✅ Freepik Image service initialized with API URL: {self.api_url}")
            else:
                print(f"⚠️ Freepik Image service initialized but API key not configured")

    def _is_configured(self) -> bool:
        """Check if Freepik API is configured"""
        self._ensure_config_loaded()
        return bool(self.api_url and self.api_token)

    def _build_headers(self) -> Dict[str, str]:
        """Build request headers"""
        self._ensure_config_loaded()
        if not self.api_token:
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")
        return {
            "x-freepik-api-key": self.api_token,
            "Content-Type": "application/json",
        }

    async def create_image_task(
        self,
        prompt: str,
        num_images: int = 1,
        aspect_ratio: str = "square_1_1",
        webhook_url: Optional[str] = None,
        styling: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> str:
        """
        Create Freepik image generation task using Imagen3
        Based on: https://docs.freepik.com/api-reference/text-to-image/imagen3/post-imagen3
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        # Use the correct endpoint from the documentation
        endpoint = f"{self.api_url}/v1/ai/text-to-image/imagen3"
        
        payload = {
            "prompt": prompt,
            "num_images": num_images,
            "aspect_ratio": aspect_ratio,
        }
        
        # Add optional parameters
        if webhook_url:
            payload["webhook_url"] = webhook_url
        if styling:
            payload["styling"] = styling

        async with HttpClient.create_aiohttp() as session:
            async with session.post(
                endpoint,
                headers=self._build_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=120.0),
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    task_id = data.get('data', {}).get('task_id', '')
                    if task_id:
                        print(f"✅ Freepik image task created: {task_id}")
                        return task_id
                    else:
                        raise Exception("No task_id in response from Freepik")
                else:
                    error_text = await response.text()
                    raise Exception(f"Failed to create Freepik image task: HTTP {response.status} - {error_text}")

    async def poll_for_task_completion(
        self,
        task_id: str,
        max_attempts: Optional[int] = None,
        interval: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Poll for task completion using the correct status endpoint
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        max_attempts = max_attempts or 150
        interval = interval or 2.0

        # Use the correct status endpoint
        status_endpoint = f"{self.api_url}/v1/ai/text-to-image/imagen3/{task_id}"

        async with HttpClient.create_aiohttp() as session:
            for _ in range(max_attempts):
                try:
                    async with session.get(
                        status_endpoint,
                        headers=self._build_headers(),
                        timeout=aiohttp.ClientTimeout(total=20.0),
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            task_data = data.get('data', {})
                            status = task_data.get('status')

                            if status == 'COMPLETED':
                                print(f"✅ Image task {task_id} completed successfully")
                                # Extract image URLs from the response
                                generated = task_data.get('generated', [])
                                if generated and len(generated) > 0:
                                    return {"result_urls": generated, "status": "succeeded"}
                                else:
                                    raise Exception("No image URLs found in completed task")
                            elif status == 'FAILED':
                                error_msg = task_data.get('error', 'Unknown error')
                                raise Exception(f"Task failed: {error_msg}")
                            elif status in ['CREATED', 'IN_PROGRESS', 'PROCESSING']:
                                # Continue polling
                                await asyncio.sleep(interval)
                                continue
                            else:
                                print(f"⚠️ Unknown status {status}")
                                await asyncio.sleep(interval)
                                continue
                        else:
                            error_text = await response.text()
                            print(f"⚠️ Error {response.status} from status endpoint: {error_text}")
                            await asyncio.sleep(interval)
                            continue
                except Exception as e:
                    print(f"⚠️ Exception during polling: {e}")
                    await asyncio.sleep(interval)
                    continue

            raise Exception(f"Task polling timeout after {max_attempts} attempts")

    async def generate_image(
        self,
        prompt: str,
        num_images: int = 1,
        aspect_ratio: str = "square_1_1",
        styling: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Complete process of generating image using Freepik API
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        # 1. Create image generation task
        task_id = await self.create_image_task(
            prompt=prompt,
            num_images=num_images,
            aspect_ratio=aspect_ratio,
            styling=styling,
            **kwargs,
        )

        if not task_id:
            raise Exception("Failed to create Freepik image task")

        # 2. Wait for task completion
        result = await self.poll_for_task_completion(task_id)
        if not result:
            raise Exception("Freepik image generation failed")

        if result.get('error'):
            raise Exception(f"Freepik image generation failed: {result['error']}")

        if not result.get('result_urls'):
            raise Exception("No result URLs found in Freepik image generation response")

        print(f"✅ Freepik image generated successfully: {result.get('result_urls')}")
        return result

    def is_configured(self) -> bool:
        """
        Check if the service is correctly configured
        """
        return self._is_configured()
