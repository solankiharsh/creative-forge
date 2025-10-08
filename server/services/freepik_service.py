import asyncio
import aiohttp
from typing import Dict, Any, Optional, List
from utils.http_client import HttpClient
from services.config_service import config_service
from utils.logger_config import logger


class FreepikService:
    """Freepik API service for video generation - ENHANCED VERSION with image generation"""

    def __init__(self):
        """Initialize Freepik service"""
        config = config_service.app_config.get('freepik', {})
        self.api_url = str(config.get("url", "https://api.freepik.com")).rstrip("/")
        self.api_token = str(config.get("api_key", ""))

        if self.api_token:
            logger.success(f"✅ Freepik service initialized with API URL: {self.api_url}")
        else:
            logger.warning(f"⚠️ Freepik service initialized but API key not configured")

    def _is_configured(self) -> bool:
        """Check if Freepik API is configured"""
        return bool(self.api_url and self.api_token)

    def _build_headers(self) -> Dict[str, str]:
        """Build request headers"""
        if not self.api_token:
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")
        return {
            "x-freepik-api-key": self.api_token,
            "Content-Type": "application/json",
        }

    async def generate_image_for_video(
        self,
        prompt: str,
        aspect_ratio: str = "widescreen_16_9",
        **kwargs: Any,
    ) -> str:
        """
        Generate an image using Freepik Imagen3 that can be used for video generation
        """
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        # Use the Imagen3 endpoint to generate an image
        endpoint = f"{self.api_url}/v1/ai/text-to-image/imagen3"
        
        payload = {
            "prompt": prompt,
            "num_images": 1,
            "aspect_ratio": aspect_ratio,
        }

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
                        logger.success(f"✅ Freepik image task created for video: {task_id}")
                        
                        # Poll for completion
                        result = await self._poll_image_task(task_id)
                        if result and result.get('result_urls'):
                            return result['result_urls'][0]
                        else:
                            raise Exception("Failed to get generated image URL")
                    else:
                        raise Exception("No task_id in response from Freepik image generation")
                else:
                    error_text = await response.text()
                    raise Exception(f"Failed to create Freepik image task: HTTP {response.status} - {error_text}")

    async def _poll_image_task(self, task_id: str) -> Dict[str, Any]:
        """Poll for image task completion"""
        max_attempts = 150
        interval = 2.0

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
                                logger.success(f"✅ Image task {task_id} completed successfully")
                                generated = task_data.get('generated', [])
                                if generated and len(generated) > 0:
                                    return {"result_urls": generated, "status": "succeeded"}
                                else:
                                    raise Exception("No image URLs found in completed task")
                            elif status == 'FAILED':
                                error_msg = task_data.get('error', 'Unknown error')
                                raise Exception(f"Image task failed: {error_msg}")
                            elif status in ['CREATED', 'IN_PROGRESS', 'PROCESSING']:
                                await asyncio.sleep(interval)
                                continue
                            else:
                                logger.warning(f"⚠️ Unknown image status {status}")
                                await asyncio.sleep(interval)
                                continue
                        else:
                            error_text = await response.text()
                            logger.warning(f"⚠️ Error {response.status} from image status endpoint: {error_text}")
                            await asyncio.sleep(interval)
                            continue
                except Exception as e:
                    logger.warning(f"⚠️ Exception during image polling: {e}")
                    await asyncio.sleep(interval)
                    continue

            raise Exception(f"Image task polling timeout after {max_attempts} attempts")

    async def create_video_task(
        self,
        prompt: str,
        first_frame_image: str,
        duration: int = 6,
        last_frame_image: Optional[str] = None,
        prompt_optimizer: bool = True,
        webhook_url: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        """
        Create Freepik video generation task using MiniMax Hailuo-02 768p
        """
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        # Use the correct endpoint from the documentation
        endpoint = f"{self.api_url}/v1/ai/image-to-video/minimax-hailuo-02-768p"
        
        payload = {
            "prompt": prompt,
            "first_frame_image": first_frame_image,
            "duration": duration,
            "prompt_optimizer": prompt_optimizer,
        }
        
        # Add optional parameters
        if last_frame_image:
            payload["last_frame_image"] = last_frame_image
        if webhook_url:
            payload["webhook_url"] = webhook_url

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
                        logger.success(f"✅ Freepik video task created: {task_id}")
                        return task_id
                    else:
                        raise Exception("No task_id in response from Freepik")
                else:
                    error_text = await response.text()
                    raise Exception(f"Failed to create Freepik video task: HTTP {response.status} - {error_text}")

    async def poll_for_task_completion(
        self,
        task_id: str,
        max_attempts: Optional[int] = None,
        interval: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Poll for task completion using the correct status endpoint
        """
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        max_attempts = max_attempts or 150
        interval = interval or 2.0

        # Use the correct status endpoint from the documentation
        status_endpoint = f"{self.api_url}/v1/ai/image-to-video/minimax-hailuo-02-768p/{task_id}"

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
                                logger.success(f"✅ Task {task_id} completed successfully")
                                # Extract video URL from the response
                                video_url = task_data.get('video_url') or task_data.get('result_url')
                                if video_url:
                                    return {"result_url": video_url, "status": "succeeded"}
                                else:
                                    # Look for video in other possible fields
                                    generated = task_data.get('generated', [])
                                    if generated and len(generated) > 0:
                                        return {"result_url": generated[0], "status": "succeeded"}
                                    else:
                                        raise Exception("No video URL found in completed task")
                            elif status == 'FAILED':
                                error_msg = task_data.get('error', 'Unknown error')
                                raise Exception(f"Task failed: {error_msg}")
                            elif status in ['CREATED', 'IN_PROGRESS', 'PROCESSING']:
                                # Continue polling
                                await asyncio.sleep(interval)
                                continue
                            else:
                                logger.warning(f"⚠️ Unknown status {status}")
                                await asyncio.sleep(interval)
                                continue
                        else:
                            error_text = await response.text()
                            logger.warning(f"⚠️ Error {response.status} from status endpoint: {error_text}")
                            await asyncio.sleep(interval)
                            continue
                except Exception as e:
                    logger.warning(f"⚠️ Exception during polling: {e}")
                    await asyncio.sleep(interval)
                    continue

            raise Exception(f"Task polling timeout after {max_attempts} attempts")

    async def generate_video_from_text(
        self,
        prompt: str,
        duration: int = 6,
        aspect_ratio: str = "widescreen_16_9",
        prompt_optimizer: bool = True,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Complete process: Generate image from text, then create video from that image
        """
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        logger.info("🎨 Step 1: Generating image from text using Freepik Imagen3...")
        
        # 1. Generate image from text
        image_url = await self.generate_image_for_video(
            prompt=prompt,
            aspect_ratio=aspect_ratio,
        )

        logger.success(f"✅ Image generated: {image_url}")
        logger.info("🎬 Step 2: Creating video from generated image...")

        # 2. Create video from the generated image
        task_id = await self.create_video_task(
            prompt=prompt,
            first_frame_image=image_url,
            duration=duration,
            prompt_optimizer=prompt_optimizer,
            **kwargs,
        )

        if not task_id:
            raise Exception("Failed to create Freepik video task")

        # 3. Wait for video completion
        result = await self.poll_for_task_completion(task_id)
        if not result:
            raise Exception("Freepik video generation failed")

        if result.get('error'):
            raise Exception(f"Freepik video generation failed: {result['error']}")

        if not result.get('result_url'):
            raise Exception("No result URL found in Freepik video generation response")

        logger.success(f"✅ Freepik video generated successfully: {result.get('result_url')}")
        return result

    async def generate_video(
        self,
        prompt: str,
        first_frame_image: str,
        duration: int = 6,
        last_frame_image: Optional[str] = None,
        prompt_optimizer: bool = True,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Generate video from existing image (for backward compatibility)
        """
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        # 1. Create video generation task
        task_id = await self.create_video_task(
            prompt=prompt,
            first_frame_image=first_frame_image,
            duration=duration,
            last_frame_image=last_frame_image,
            prompt_optimizer=prompt_optimizer,
            **kwargs,
        )

        if not task_id:
            raise Exception("Failed to create Freepik video task")

        # 2. Wait for task completion
        result = await self.poll_for_task_completion(task_id)
        if not result:
            raise Exception("Freepik video generation failed")

        if result.get('error'):
            raise Exception(f"Freepik video generation failed: {result['error']}")

        if not result.get('result_url'):
            raise Exception("No result URL found in Freepik video generation response")

        logger.success(f"✅ Freepik video generated successfully: {result.get('result_url')}")
        return result

    def is_configured(self) -> bool:
        """
        Check if the service is correctly configured
        """
        return self._is_configured()
