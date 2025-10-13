"""
Freepik Video Generation Service
Handles API interactions with Freepik's video generation APIs:
- Kling v2.5 Pro (image-to-video with motion control)
- Minimax Hailuo 02 768p/1080p (text-to-video or keyframe video)
"""

import asyncio
import aiohttp
from typing import Dict, Any, Optional, List
from utils.http_client import HttpClient
from services.config_service import config_service
from utils.logger_config import logger


class FreepikVideoService:
    """
    Freepik Video API service for video generation
    
    Supported Models:
    1. Kling v2.5 Pro - Image-to-video with motion/camera control
    2. Minimax Hailuo 02 768p - Text/image-to-video with keyframes
    3. Minimax Hailuo 02 1080p - Same as 768p but higher quality
    
    Endpoints:
    - POST /v1/ai/image-to-video/kling-v2-5-pro - Create Kling task
    - GET /v1/ai/image-to-video/kling-v2-5-pro/{task-id} - Get Kling status
    - POST /v1/ai/image-to-video/minimax-hailuo-02-768p - Create Minimax 768p task
    - GET /v1/ai/image-to-video/minimax-hailuo-02-768p/{task-id} - Get Minimax 768p status
    - POST /v1/ai/image-to-video/minimax-hailuo-02-1080p - Create Minimax 1080p task
    - GET /v1/ai/image-to-video/minimax-hailuo-02-1080p/{task-id} - Get Minimax 1080p status
    
    Task Status Flow:
    CREATED → IN_PROGRESS → COMPLETED (with video URLs)
                          → FAILED (with error message)
    """

    def __init__(self):
        """Initialize Freepik Video service with lazy config loading"""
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
                logger.info(f"✅ Freepik Video service initialized with API URL: {self.api_url}")
            else:
                logger.warning(f"⚠️ Freepik Video service initialized but API key not configured")

    def is_configured(self) -> bool:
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
            raise ValueError("Freepik API key is not configured. Please add FREEPIK_API_KEY to .env")
        return {
            "x-freepik-api-key": self.api_token,
            "Content-Type": "application/json",
        }

    # =========================================================================
    # KLING V2.5 PRO - Image-to-Video
    # =========================================================================

    async def create_kling_task(
        self,
        image: str,
        prompt: str,
        negative_prompt: Optional[str] = None,
        duration: int = 5,
        cfg_scale: float = 0.5,
        webhook_url: Optional[str] = None,
    ) -> str:
        """
        Create Freepik Kling v2.5 Pro video generation task
        
        Args:
            image: Input image URL or base64 string (required)
            prompt: Text prompt describing motion/camera movement
            negative_prompt: What to avoid in the video
            duration: Video duration (5 seconds for Kling)
            cfg_scale: CFG scale (0.5 recommended)
            webhook_url: Optional webhook for async notifications
        
        Returns:
            str: Task ID for polling status
            
        Raises:
            ValueError: If API not configured
            Exception: If API request fails
        """
        self._ensure_config_loaded()
        if not self.is_configured():
            raise ValueError("Freepik API key is not configured")

        endpoint = f"{self.api_url}/v1/ai/image-to-video/kling-v2-5-pro"
        
        # Build payload
        payload: Dict[str, Any] = {
            "image": image,
            "prompt": prompt,
            "duration": str(duration),
            "cfg_scale": cfg_scale,
        }
        
        if negative_prompt:
            payload["negative_prompt"] = negative_prompt
        if webhook_url:
            payload["webhook_url"] = webhook_url

        logger.info(f"🎬 Creating Kling v2.5 Pro task with prompt: {prompt[:100]}...")

        async with HttpClient.create_aiohttp() as session:
            async with session.post(
                endpoint,
                headers=self._build_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=60.0),
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    task_id = data.get('data', {}).get('task_id')
                    if task_id:
                        logger.success(f"✅ Kling task created: {task_id}")
                        return task_id
                    else:
                        raise Exception("No task_id in Kling response")
                else:
                    error_text = await response.text()
                    raise Exception(
                        f"Failed to create Kling task: HTTP {response.status} - {error_text}"
                    )

    async def get_kling_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        Get status of a Kling v2.5 Pro task
        
        Args:
            task_id: Task identifier
            
        Returns:
            Dict with status, generated video URLs (if completed), and task metadata
        """
        self._ensure_config_loaded()
        endpoint = f"{self.api_url}/v1/ai/image-to-video/kling-v2-5-pro/{task_id}"

        async with HttpClient.create_aiohttp() as session:
            async with session.get(
                endpoint,
                headers=self._build_headers(),
                timeout=aiohttp.ClientTimeout(total=30.0),
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(
                        f"Failed to get Kling task status: HTTP {response.status} - {error_text}"
                    )

    # =========================================================================
    # MINIMAX HAILUO 02 - Text/Image-to-Video
    # =========================================================================

    async def create_minimax_task(
        self,
        prompt: str,
        resolution: str = "768p",  # "768p" or "1080p"
        first_frame_image: Optional[str] = None,
        last_frame_image: Optional[str] = None,
        duration: int = 6,
        prompt_optimizer: bool = True,
        webhook_url: Optional[str] = None,
    ) -> str:
        """
        Create Freepik Minimax Hailuo 02 video generation task
        
        Args:
            prompt: Text prompt for video generation
            resolution: "768p" or "1080p"
            first_frame_image: Optional start keyframe image (URL or base64)
            last_frame_image: Optional end keyframe image (URL or base64)
            duration: Video duration (6 seconds for Minimax)
            prompt_optimizer: Enable automatic prompt enhancement
            webhook_url: Optional webhook for async notifications
        
        Returns:
            str: Task ID for polling status
            
        Raises:
            ValueError: If API not configured or invalid resolution
            Exception: If API request fails
        """
        self._ensure_config_loaded()
        if not self.is_configured():
            raise ValueError("Freepik API key is not configured")

        # Determine endpoint based on resolution
        if resolution == "768p":
            endpoint = f"{self.api_url}/v1/ai/image-to-video/minimax-hailuo-02-768p"
        elif resolution == "1080p":
            endpoint = f"{self.api_url}/v1/ai/image-to-video/minimax-hailuo-02-1080p"
        else:
            raise ValueError(f"Invalid resolution: {resolution}. Must be '768p' or '1080p'")
        
        # Build payload
        payload: Dict[str, Any] = {
            "prompt": prompt,
            "duration": duration,
            "prompt_optimizer": prompt_optimizer,
        }
        
        if first_frame_image:
            payload["first_frame_image"] = first_frame_image
        if last_frame_image:
            payload["last_frame_image"] = last_frame_image
        if webhook_url:
            payload["webhook_url"] = webhook_url

        logger.info(f"🎬 Creating Minimax Hailuo 02 {resolution} task with prompt: {prompt[:100]}...")

        async with HttpClient.create_aiohttp() as session:
            async with session.post(
                endpoint,
                headers=self._build_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=60.0),
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    task_id = data.get('data', {}).get('task_id')
                    if task_id:
                        logger.success(f"✅ Minimax {resolution} task created: {task_id}")
                        return task_id
                    else:
                        raise Exception("No task_id in Minimax response")
                else:
                    error_text = await response.text()
                    raise Exception(
                        f"Failed to create Minimax task: HTTP {response.status} - {error_text}"
                    )

    async def get_minimax_task_status(self, task_id: str, resolution: str = "768p") -> Dict[str, Any]:
        """
        Get status of a Minimax Hailuo 02 task
        
        Args:
            task_id: Task identifier
            resolution: "768p" or "1080p"
            
        Returns:
            Dict with status, generated video URLs (if completed), and task metadata
        """
        self._ensure_config_loaded()
        
        if resolution == "768p":
            endpoint = f"{self.api_url}/v1/ai/image-to-video/minimax-hailuo-02-768p/{task_id}"
        elif resolution == "1080p":
            endpoint = f"{self.api_url}/v1/ai/image-to-video/minimax-hailuo-02-1080p/{task_id}"
        else:
            raise ValueError(f"Invalid resolution: {resolution}. Must be '768p' or '1080p'")

        async with HttpClient.create_aiohttp() as session:
            async with session.get(
                endpoint,
                headers=self._build_headers(),
                timeout=aiohttp.ClientTimeout(total=30.0),
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(
                        f"Failed to get Minimax task status: HTTP {response.status} - {error_text}"
                    )

    # =========================================================================
    # UNIFIED POLLING
    # =========================================================================

    async def poll_for_completion(
        self,
        task_id: str,
        model_type: str,  # "kling", "minimax-768p", "minimax-1080p"
        timeout: int = 600,  # 10 minutes default
        poll_interval: int = 5,
        session_id: Optional[str] = None,
        tool_call_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Poll task status until completion or timeout
        
        Args:
            task_id: Task identifier
            model_type: "kling", "minimax-768p", or "minimax-1080p"
            timeout: Maximum wait time in seconds
            poll_interval: Seconds between status checks
            session_id: Optional session ID for websocket progress updates
            tool_call_id: Optional tool call ID for websocket progress updates
            
        Returns:
            Dict with completed task data including video URLs
            
        Raises:
            TimeoutError: If task doesn't complete within timeout
            Exception: If task fails or API errors
        """
        start_time = asyncio.get_event_loop().time()
        attempt = 0
        last_status = None

        # Determine model name for progress messages
        if model_type == "kling":
            model_name = "Freepik Kling v2.5 Pro"
        elif model_type == "minimax-768p":
            model_name = "Freepik Minimax Hailuo 768p"
        elif model_type == "minimax-1080p":
            model_name = "Freepik Minimax Hailuo 1080p"
        else:
            model_name = "Freepik"

        while True:
            attempt += 1
            elapsed = asyncio.get_event_loop().time() - start_time

            if elapsed > timeout:
                raise TimeoutError(
                    f"Video generation timed out after {timeout}s (task_id: {task_id})"
                )

            # Get status based on model type
            if model_type == "kling":
                result = await self.get_kling_task_status(task_id)
            elif model_type in ["minimax-768p", "minimax-1080p"]:
                resolution = "768p" if model_type == "minimax-768p" else "1080p"
                result = await self.get_minimax_task_status(task_id, resolution)
            else:
                raise ValueError(f"Invalid model_type: {model_type}")

            data = result.get('data', {})
            status = data.get('status', 'UNKNOWN')

            # Estimate progress percentage based on elapsed time and status
            if status == 'CREATED':
                progress = 10
            elif status == 'IN_PROGRESS':
                # Estimate progress from 10% to 90% based on elapsed time
                # Assume average generation time is 6 minutes
                progress = min(90, 10 + int((elapsed / 360) * 80))
            elif status == 'COMPLETED':
                progress = 100
            else:
                progress = 0

            logger.info(
                f"🔄 Poll #{attempt} ({elapsed:.1f}s): Task {task_id} status = {status} ({progress}%)"
            )

            # Send progress update to frontend if status changed
            if status != last_status and session_id and tool_call_id:
                try:
                    from services.websocket_service import send_to_websocket
                    await send_to_websocket(
                        session_id,
                        {
                            "type": "tool_call_progress",
                            "tool_call_id": tool_call_id,
                            "session_id": session_id,
                            "update": f"{model_name}: {progress}% - {status.lower()}",
                        },
                    )
                except Exception as e:
                    logger.warning(f"⚠️  Failed to send websocket update: {e}")
                
                last_status = status

            if status == 'COMPLETED':
                # Clear progress indicator
                if session_id and tool_call_id:
                    try:
                        from services.websocket_service import send_to_websocket
                        await send_to_websocket(
                            session_id,
                            {
                                "type": "tool_call_progress",
                                "tool_call_id": tool_call_id,
                                "session_id": session_id,
                                "update": "",  # Clear progress
                            },
                        )
                    except Exception as e:
                        logger.warning(f"⚠️  Failed to clear websocket progress: {e}")
                
                generated = data.get('generated', [])
                if generated:
                    logger.success(f"✅ Video generation complete! URLs: {len(generated)} videos")
                    return result
                else:
                    raise Exception("Task completed but no video URLs returned")

            elif status == 'FAILED':
                error_msg = data.get('error', 'Unknown error')
                raise Exception(f"Video generation failed: {error_msg}")

            elif status in ['CREATED', 'IN_PROGRESS']:
                logger.info(f"   ⏳ Task still processing... waiting {poll_interval}s")
                await asyncio.sleep(poll_interval)

            else:
                logger.warning(f"⚠️ Unknown status: {status}, continuing to poll...")
                await asyncio.sleep(poll_interval)

    # =========================================================================
    # HIGH-LEVEL GENERATION METHODS
    # =========================================================================

    async def generate_video_kling(
        self,
        image: str,
        prompt: str,
        negative_prompt: Optional[str] = None,
        duration: int = 5,
        cfg_scale: float = 0.5,
        timeout: int = 600,
        session_id: Optional[str] = None,
        tool_call_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Complete Kling v2.5 Pro video generation with polling
        
        Args:
            image: Input image for video generation
            prompt: Motion/camera movement prompt
            negative_prompt: What to avoid
            duration: Video duration (5s for Kling)
            cfg_scale: CFG scale (0.5 recommended)
            timeout: Max wait time
            session_id: Session ID for progress updates
            tool_call_id: Tool call ID for progress updates
            
        Returns:
            Dict with video URLs and metadata
        """
        logger.info(f"🎬 Starting Kling v2.5 Pro video generation...")
        
        # Create task
        task_id = await self.create_kling_task(
            image=image,
            prompt=prompt,
            negative_prompt=negative_prompt,
            duration=duration,
            cfg_scale=cfg_scale,
        )

        # Poll for completion
        result = await self.poll_for_completion(
            task_id=task_id,
            model_type="kling",
            timeout=timeout,
            session_id=session_id,
            tool_call_id=tool_call_id,
        )

        return result

    async def generate_video_minimax(
        self,
        prompt: str,
        resolution: str = "768p",
        first_frame_image: Optional[str] = None,
        last_frame_image: Optional[str] = None,
        duration: int = 6,
        prompt_optimizer: bool = True,
        timeout: int = 600,
        session_id: Optional[str] = None,
        tool_call_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Complete Minimax Hailuo 02 video generation with polling
        
        Args:
            prompt: Video generation prompt
            resolution: "768p" or "1080p"
            first_frame_image: Optional start keyframe
            last_frame_image: Optional end keyframe
            duration: Video duration (6s for Minimax)
            prompt_optimizer: Enable prompt enhancement
            timeout: Max wait time
            session_id: Session ID for progress updates
            tool_call_id: Tool call ID for progress updates
            
        Returns:
            Dict with video URLs and metadata
        """
        logger.info(f"🎬 Starting Minimax Hailuo 02 {resolution} video generation...")
        
        # Create task
        task_id = await self.create_minimax_task(
            prompt=prompt,
            resolution=resolution,
            first_frame_image=first_frame_image,
            last_frame_image=last_frame_image,
            duration=duration,
            prompt_optimizer=prompt_optimizer,
        )

        # Poll for completion
        model_type = f"minimax-{resolution}"
        result = await self.poll_for_completion(
            task_id=task_id,
            model_type=model_type,
            timeout=timeout,
            session_id=session_id,
            tool_call_id=tool_call_id,
        )

        return result

