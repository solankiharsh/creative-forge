# services/OpenAIAgents_service/creativeforge_service.py

import asyncio
import aiohttp
from typing import Dict, Any, Optional, List
from utils.http_client import HttpClient
from services.config_service import config_service
from utils.logger_config import logger


class CreativeForgeService:
    """Creative Forge cloud API service"""

    def __init__(self):
        """Initialize Creative Forge service"""
        config = config_service.app_config.get('creativeforge', {})
        self.api_url = str(config.get("url", "")).rstrip("/")
        self.api_token = str(config.get("api_key", ""))

        if not self.api_url:
            raise ValueError("Creative Forge API URL is not configured")
        if not self.api_token:
            raise ValueError("Creative Forge API token is not configured")

        # ensure API address ends with /api/v1
        if not self.api_url.endswith('/api/v1'):
            self.api_url = f"{self.api_url}/api/v1"

        logger.success(f"✅ Creative Forge service initialized with API URL: {self.api_url}")

    def _is_configured(self) -> bool:
        """Check if Creative Forge API is configured"""
        return bool(self.api_url and self.api_token)

    def _build_headers(self) -> Dict[str, str]:
        """Build request headers"""
        return {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }

    async def create_magic_task(self, image_content: str) -> str:
        """
        Create cloud magic image generation task

        Args:
            image_content: image content (base64 or URL)

        Returns:
            str: task ID, return empty string if failed
        """
        try:
            if not image_content or not image_content.startswith('data:image/'):
                logger.error("❌ Invalid image content format")
                return ""

            async with HttpClient.create_aiohttp() as session:
                async with session.post(
                    f"{self.api_url}/image/magic",
                    headers=self._build_headers(),
                    json={"image": image_content},
                    timeout=aiohttp.ClientTimeout(total=60.0),
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        task_id = data.get('task_id', '')
                        if task_id:
                            logger.success(f"✅ Magic task created: {task_id}")
                            return task_id
                        else:
                            logger.error("❌ No task_id in response")
                            return ""
                    else:
                        error_text = await response.text()
                        logger.error(
                            f"❌ Failed to create magic task: {response.status} - {error_text}"
                        )
                        return ""

        except Exception as e:
            logger.error(f"❌ Error creating magic task: {e}")
            return ""

    async def create_video_task(
        self,
        prompt: str,
        model: str,
        resolution: Optional[str] = None,
        duration: Optional[int] = None,
        aspect_ratio: Optional[str] = None,
        input_images: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> str:
        """
        Create cloud video generation task

        Args:
            prompt: video generation prompt
            model: video generation model
            resolution: video resolution
            duration: video duration (seconds)
            aspect_ratio: aspect ratio
            input_images: input image list (optional)
            **kwargs: other parameters

        Returns:
            str: task ID

        Raises:
            Exception: when task creation fails
        """
        async with HttpClient.create_aiohttp() as session:
            payload = {
                "prompt": prompt,
                "model": model,
                "resolution": resolution,
                "duration": duration,
                "aspect_ratio": aspect_ratio,
                **kwargs,
            }

            if input_images:
                payload["input_images"] = input_images

            async with session.post(
                f"{self.api_url}/video/sunra/generations",
                headers=self._build_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=120.0),
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    task_id = data.get('task_id', '')
                    if task_id:
                        logger.success(f"✅ Video task created: {task_id}")
                        return task_id
                    else:
                        raise Exception("No task_id in response")
                else:
                    error_text = await response.text()
                    raise Exception(
                        f"Failed to create video task: HTTP {response.status} - {error_text}"
                    )

    async def poll_for_task_completion(
        self,
        task_id: str,
        max_attempts: Optional[int] = None,
        interval: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Poll for task completion

        Args:
            task_id: Task ID
            max_attempts: Maximum polling attempts
            interval: Polling interval (seconds)

        Returns:
            Dict[str, Any]: Task result

        Raises:
            Exception: When task fails or times out
        """
        max_attempts = max_attempts or 150  # Default maximum polling attempts 150
        interval = interval or 2.0  # Default polling interval 2 seconds

        async with HttpClient.create_aiohttp() as session:
            for _ in range(max_attempts):
                async with session.get(
                    f"{self.api_url}/task/{task_id}",
                    headers=self._build_headers(),
                    timeout=aiohttp.ClientTimeout(total=20.0),
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get('success') and data.get('data', {}).get('found'):
                            task = data['data']['task']
                            status = task.get('status')

                            if status == 'succeeded':
                                logger.success(f"✅ Task {task_id} completed successfully")
                                return task
                            elif status == 'failed':
                                error_msg = task.get('error', 'Unknown error')
                                raise Exception(f"Task failed: {error_msg}")
                            elif status == 'cancelled':
                                raise Exception("Task was cancelled")
                            elif status == 'processing':
                                # Continue polling
                                await asyncio.sleep(interval)
                                continue
                            else:
                                raise Exception(f"Unknown task status: {status}")
                        else:
                            raise Exception("Task not found")
                    else:
                        raise Exception(
                            f"Failed to get task status: HTTP {response.status}"
                        )

            raise Exception(f"Task polling timeout after {max_attempts} attempts")

    async def generate_magic_image(
        self, image_content: str
    ) -> Optional[Dict[str, Any]]:
        """
        Complete process of generating magic image

        Args:
            image_content: Image content (base64 or URL)

        Returns:
            Dict[str, Any]: Task result containing result_url, return dictionary containing error information if failed
        """
        try:
            # 1. Create task
            task_id = await self.create_magic_task(image_content)
            if not task_id:
                logger.error("❌ Failed to create magic task")
                return {"error": "Failed to create magic task"}

            # 2. Wait for task completion
            result = await self.poll_for_task_completion(
                task_id, max_attempts=120, interval=5.0
            )  # 10 minutes
            if not result:
                logger.error("❌ Magic generation failed")
                return {"error": "Magic generation failed"}

            if not result.get('result_url'):
                error_msg = result.get('error', 'No result URL found')
                logger.error(f"❌ Magic generation failed: {error_msg}")
                return {"error": f"Magic generation failed: {error_msg}"}

            logger.success(f"✅ Magic image generated successfully: {result.get('result_url')}")
            return result

        except Exception as e:
            error_msg = f"Error in magic image generation: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return {"error": error_msg}

    async def generate_video(
        self,
        prompt: str,
        model: str,
        resolution: Optional[str] = None,
        duration: Optional[int] = None,
        aspect_ratio: Optional[str] = None,
        input_images: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Complete process of generating video

        Args:
            prompt: Video generation prompt
            model: Video generation model
            resolution: Video resolution
            duration: Video duration (seconds)
            aspect_ratio: Aspect ratio
            input_images: Input image list (optional)
            **kwargs: Other parameters

        Returns:
            Dict[str, Any]: Task result containing result_url

        Raises:
            Exception: When video generation fails
        """
        # 1. Create video generation task
        task_id = await self.create_video_task(
            prompt=prompt,
            model=model,
            resolution=resolution,
            duration=duration,
            aspect_ratio=aspect_ratio,
            input_images=input_images,
            **kwargs,
        )

        if not task_id:
            raise Exception("Failed to create video task")

        # 2. Wait for task completion
        result = await self.poll_for_task_completion(task_id)
        if not result:
            raise Exception("Video generation failed")

        if result.get('error'):
            raise Exception(f"Video generation failed: {result['error']}")

        if not result.get('result_url'):
            raise Exception("No result URL found in video generation response")

        logger.success(f"✅ Video generated successfully: {result.get('result_url')}")
        return result

    async def generate_video_by_seedance(
        self,
        prompt: str,
        model: str,
        resolution: str = "480p",
        duration: int = 5,
        aspect_ratio: str = "16:9",
        input_images: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Complete process of generating video using Seedance model

        Args:
            prompt: Video generation prompt
            model: Video generation model
            resolution: Video resolution
            duration: Video duration (seconds)
            aspect_ratio: Aspect ratio
            input_images: Input image list (optional)
            **kwargs: Other parameters

        Returns:
            Dict[str, Any]: Task result containing result_url

        Raises:
            Exception: When video generation fails
        """
        # 1. Create Seedance video generation task
        async with HttpClient.create_aiohttp() as session:
            payload = {
                "prompt": prompt,
                "model": model,
                "resolution": resolution,
                "duration": duration,
                "aspect_ratio": aspect_ratio,
                **kwargs,
            }

            if input_images:
                payload["input_images"] = input_images

            async with session.post(
                f"{self.api_url}/video/seedance/generation",
                headers=self._build_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=120.0),
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    task_id = data.get('task_id', '')
                    if not task_id:
                        raise Exception("No task_id in response")
                else:
                    error_text = await response.text()
                    raise Exception(
                        f"Failed to create Seedance video task: HTTP {response.status} - {error_text}"
                    )

        logger.success(f"✅ Seedance video task created: {task_id}")

        # 2. Wait for task completion
        result = await self.poll_for_task_completion(task_id)
        if not result:
            raise Exception("Seedance video generation failed")

        if result.get('error'):
            raise Exception(f"Seedance video generation failed: {result['error']}")

        if not result.get('result_url'):
            raise Exception("No result URL found in Seedance video generation response")

        logger.success(f"✅ Seedance video generated successfully: {result.get('result_url')}")
        return result

    async def create_midjourney_task(
        self, prompt: str, model: str = "midjourney", **kwargs: Any
    ) -> str:
        """
        Create cloud Midjourney image generation task

        Args:
            prompt: Image generation prompt
            model: Image generation model (default is midjourney)
            **kwargs: Other parameters (such as mode etc.)

        Returns:
            str: Task ID

        Raises:
            Exception: When task creation fails
        """
        async with HttpClient.create_aiohttp() as session:
            payload = {"prompt": prompt, "model": model, **kwargs}

            async with session.post(
                f"{self.api_url}/image/midjourney/generation",
                headers=self._build_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=60.0),
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    task_id = data.get('task_id', '')
                    if task_id:
                        logger.success(f"✅ Midjourney task created: {task_id}")
                        return task_id
                    else:
                        raise Exception("No task_id in response")
                else:
                    error_text = await response.text()
                    raise Exception(
                        f"Failed to create Midjourney task: HTTP {response.status} - {error_text}"
                    )

    async def generate_image_by_midjourney(
        self, prompt: str, model: str = "midjourney", **kwargs: Any
    ) -> Dict[str, Any]:
        """
        Complete process of generating image using Midjourney

        Args:
            prompt: Image generation prompt
            model: Image generation model (default is midjourney)
            **kwargs: Other parameters (such as mode etc.)

        Returns:
            Dict[str, Any]: Task result containing result_url

        Raises:
            Exception: When image generation fails
        """
        # 1. Create Midjourney image generation task
        task_id = await self.create_midjourney_task(
            prompt=prompt, model=model, **kwargs
        )

        if not task_id:
            raise Exception("Failed to create Midjourney task")

        # 2. Wait for task completion
        task_result = await self.poll_for_task_completion(
            task_id, max_attempts=150, interval=2.0
        )
        logger.debug(f"🎨 Midjourney task result: {task_result}")
        if not task_result:
            raise Exception("Midjourney image generation failed")

        if task_result.get('error'):
            raise Exception(
                f"Midjourney image generation failed: {task_result['error']}"
            )

        if not task_result.get('result'):
            raise Exception("No result found in Midjourney image generation response")

        result = task_result.get('result')
        logger.success(f"✅ Midjourney image generated successfully: {result}")
        return result or {}

    def is_configured(self) -> bool:
        """
        Check if the service is correctly configured

        Returns:
            bool: Whether the configuration is valid
        """
        return self._is_configured()
