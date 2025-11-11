"""
Freepik Wan v2.2 Image-to-Video Generation Service
Handles API interactions with Freepik's Wan v2.2 API for image-to-video conversion
Supports multiple resolutions: 720p, 580p, 480p
"""

import asyncio
import aiohttp
from typing import Dict, Any, Optional
from utils.http_client import HttpClient
from services.config_service import config_service
from utils.logger_config import logger


class FreepikWanService:
    """
    Freepik Wan v2.2 API service for image-to-video generation
    
    Endpoints:
    - POST /v1/ai/image-to-video/wan-v2-2-{resolution} - Create video task
    - GET /v1/ai/image-to-video/wan-v2-2-{resolution}/{task-id} - Get task status
    
    Supported Resolutions: 720p, 580p, 480p
    
    Task Status Flow:
    CREATED → IN_PROGRESS → COMPLETED (with video URL)
                          → FAILED (with error message)
    """

    def __init__(self):
        """Initialize Freepik Wan service with lazy config loading"""
        self.api_url = None
        self.api_token = None
        self._config_loaded = False

    def _ensure_config_loaded(self):
        """Ensure configuration is loaded from config service"""
        if not self._config_loaded:
            config = config_service.app_config.get('freepik', {})
            self.api_url = str(config.get("url", "https://api.freepik.com")).rstrip("/")
            self.api_token = str(config.get("api_key", ""))
            self._config_loaded = True
            
            if self.api_token:
                logger.info(f"✅ Freepik Wan service initialized with API URL: {self.api_url}")
            else:
                logger.warning(f"⚠️ Freepik Wan service initialized but API key not configured")

    def _is_configured(self) -> bool:
        """Check if Freepik API is configured"""
        self._ensure_config_loaded()
        return bool(self.api_url and self.api_token)

    def _build_headers(self) -> Dict[str, str]:
        """
        Build request headers with Freepik API key
        
        Returns:
            Dict with x-freepik-api-key header
        """
        self._ensure_config_loaded()
        if not self.api_token:
            raise ValueError("Freepik API key is not configured. Please add your API key in config.toml")
        return {
            "x-freepik-api-key": self.api_token,
            "Content-Type": "application/json",
        }

    def _validate_resolution(self, resolution: str) -> str:
        """
        Validate and normalize resolution parameter
        
        Args:
            resolution: Resolution string (720p, 580p, or 480p)
            
        Returns:
            str: Validated resolution
            
        Raises:
            ValueError: If resolution is not supported
        """
        valid_resolutions = ['720p', '580p', '480p']
        if resolution not in valid_resolutions:
            raise ValueError(f"Unsupported resolution: {resolution}. Must be one of {valid_resolutions}")
        return resolution

    async def create_video_task(
        self,
        image: str,
        prompt: str,
        duration: str,
        aspect_ratio: str,
        resolution: str,
        seed: Optional[int] = None,
        webhook_url: Optional[str] = None,
    ) -> str:
        """
        Create Freepik Wan v2.2 video generation task
        
        Args:
            image: Input image (URL or base64 encoded string)
            prompt: Motion/camera control prompt
            duration: Video duration ("5" or "10" seconds as string)
            aspect_ratio: Aspect ratio ("auto", "16:9", "9:16", "1:1")
            resolution: Video resolution ("720p", "580p", or "480p")
            seed: Optional random seed (0-2147483647)
            webhook_url: Optional webhook for async notifications
        
        Returns:
            str: Task ID for polling status
            
        Raises:
            ValueError: If API not configured or invalid parameters
            Exception: If API request fails
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured")

        # Validate resolution
        resolution = self._validate_resolution(resolution)
        
        endpoint = f"{self.api_url}/v1/ai/image-to-video/wan-v2-2-{resolution}"
        
        # Build payload
        payload = {
            "image": image,
            "prompt": prompt,
            "duration": str(duration),  # Ensure it's a string
            "aspect_ratio": aspect_ratio,
        }
        
        # Add optional parameters
        if seed is not None:
            payload["seed"] = seed
        if webhook_url:
            payload["webhook_url"] = webhook_url

        logger.info(f"🎬 Creating Wan v2.2 {resolution} video task")
        logger.debug(f"   Prompt: {prompt[:100]}...")
        logger.debug(f"   Duration: {duration}s, Aspect: {aspect_ratio}, Resolution: {resolution}")

        async with HttpClient.create_aiohttp() as session:
            async with session.post(
                endpoint,
                headers=self._build_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=30.0),
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    task_id = data.get('data', {}).get('task_id', '')
                    if task_id:
                        logger.success(f"✅ Wan v2.2 {resolution} task created: {task_id}")
                        return task_id
                    else:
                        raise Exception(f"No task_id in response from Freepik Wan v2.2 {resolution}")
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Wan v2.2 {resolution} task creation failed: HTTP {response.status}")
                    raise Exception(f"Failed to create Wan v2.2 {resolution} task: HTTP {response.status} - {error_text}")

    async def get_task_status(self, task_id: str, resolution: str) -> Dict[str, Any]:
        """
        Get the status of a Wan v2.2 video generation task
        
        Args:
            task_id: The task ID returned from create_video_task
            resolution: The resolution used ("720p", "580p", or "480p")
            
        Returns:
            Dict with task status and data:
            {
                "task_id": "...",
                "status": "CREATED" | "IN_PROGRESS" | "COMPLETED" | "FAILED",
                "video_url": "..."  # Only present when COMPLETED
            }
            
        Raises:
            Exception: If API request fails
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured")

        # Validate resolution
        resolution = self._validate_resolution(resolution)
        
        endpoint = f"{self.api_url}/v1/ai/image-to-video/wan-v2-2-{resolution}/{task_id}"

        async with HttpClient.create_aiohttp() as session:
            async with session.get(
                endpoint,
                headers=self._build_headers(),
                timeout=aiohttp.ClientTimeout(total=20.0),
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('data', {})
                else:
                    error_text = await response.text()
                    raise Exception(f"Failed to get task status: HTTP {response.status} - {error_text}")

    async def poll_for_completion(
        self,
        task_id: str,
        resolution: str,
        max_attempts: int = 150,
        interval: float = 2.0,
    ) -> Dict[str, Any]:
        """
        Poll for task completion with retry logic
        
        Args:
            task_id: The task ID to poll
            resolution: The resolution used ("720p", "580p", or "480p")
            max_attempts: Maximum number of poll attempts (default 150 = 5 minutes)
            interval: Seconds between polls (default 2.0)
            
        Returns:
            Dict with result URL and status:
            {
                "result_url": "https://...",
                "status": "succeeded"
            }
            
        Raises:
            Exception: If task fails or timeout occurs
        """
        logger.info(f"⏳ Polling for Wan v2.2 {resolution} task completion: {task_id}")
        logger.debug(f"   Max attempts: {max_attempts}, Interval: {interval}s")

        for attempt in range(max_attempts):
            try:
                task_data = await self.get_task_status(task_id, resolution)
                status = task_data.get('status')

                if status == 'COMPLETED':
                    video_url = task_data.get('video_url') or task_data.get('generated')
                    if video_url:
                        logger.success(f"✅ Wan v2.2 {resolution} task completed")
                        return {"result_url": video_url, "status": "succeeded"}
                    else:
                        raise Exception("Task completed but no video URL found")
                        
                elif status == 'FAILED':
                    error_msg = task_data.get('error', 'Unknown error')
                    logger.error(f"❌ Wan v2.2 {resolution} task failed: {error_msg}")
                    raise Exception(f"Task failed: {error_msg}")
                    
                elif status in ['CREATED', 'IN_PROGRESS']:
                    # Still processing - continue polling
                    if attempt % 10 == 0:  # Log progress every 20 seconds
                        logger.debug(f"   Status: {status} (attempt {attempt + 1}/{max_attempts})")
                    await asyncio.sleep(interval)
                    continue
                    
                else:
                    logger.warning(f"⚠️ Unknown status: {status}")
                    await asyncio.sleep(interval)
                    continue
                    
            except Exception as e:
                # Log but continue polling unless it's the last attempt
                if attempt < max_attempts - 1:
                    logger.debug(f"   Polling error (attempt {attempt + 1}): {e}")
                    await asyncio.sleep(interval)
                    continue
                else:
                    raise

        raise Exception(f"Task polling timeout after {max_attempts} attempts ({max_attempts * interval}s)")

    async def generate_video(
        self,
        image: str,
        prompt: str,
        duration: str = "5",
        aspect_ratio: str = "auto",
        resolution: str = "720p",
        seed: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Complete orchestration: Create task, poll for completion, return result
        
        This is the main method to use for video generation. It handles the full workflow:
        1. Create video task
        2. Poll for completion
        3. Return final result with video URL
        
        Args:
            image: Input image (URL or base64 encoded string)
            prompt: Motion/camera control prompt
            duration: Video duration ("5" or "10" seconds, default "5")
            aspect_ratio: Aspect ratio ("auto", "16:9", "9:16", "1:1", default "auto")
            resolution: Video resolution ("720p", "580p", "480p", default "720p")
            seed: Optional random seed for reproducibility
            
        Returns:
            Dict with result URL:
            {
                "result_url": "https://...",
                "status": "succeeded"
            }
            
        Raises:
            ValueError: If API not configured or invalid parameters
            Exception: If generation fails
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured")

        # Step 1: Create task
        task_id = await self.create_video_task(
            image=image,
            prompt=prompt,
            duration=duration,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
            seed=seed,
        )

        if not task_id:
            raise Exception(f"Failed to create Wan v2.2 {resolution} task")

        # Step 2: Wait for completion
        result = await self.poll_for_completion(task_id, resolution)
        if not result:
            raise Exception(f"Wan v2.2 {resolution} generation failed")

        if result.get('error'):
            raise Exception(f"Wan v2.2 {resolution} generation failed: {result['error']}")

        if not result.get('result_url'):
            raise Exception(f"No result URL found in Wan v2.2 {resolution} response")

        logger.success(f"🎉 Wan v2.2 {resolution} generation completed")
        return result

    def is_configured(self) -> bool:
        """
        Check if the service is correctly configured with API key
        
        Returns:
            bool: True if API key is configured
        """
        return self._is_configured()

