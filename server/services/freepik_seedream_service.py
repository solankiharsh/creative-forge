"""
Freepik Seedream v4 Image Generation Service
Handles API interactions with Freepik's Seedream v4 text-to-image API
"""

import asyncio
import aiohttp
from typing import Dict, Any, Optional, List, Callable, Coroutine
from collections.abc import Coroutine as CoroutineABC
from utils.http_client import HttpClient
from services.config_service import config_service
from utils.logger_config import logger


class FreepikSeedreamService:
    """
    Freepik Seedream v4 API service for text-to-image generation
    
    Endpoints:
    - POST /v1/ai/text-to-image/seedream-v4 - Create generation task
    - GET /v1/ai/text-to-image/seedream-v4/{task-id} - Get task status
    - POST /v1/ai/text-to-image/seedream-v4-edit - Create edit task with reference images
    
    Task Status Flow:
    CREATED → IN_PROGRESS → COMPLETED (with image URLs)
                          → FAILED (with error message)
    """

    def __init__(self):
        """Initialize Freepik Seedream service with lazy config loading"""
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
                logger.info(f"✅ Freepik Seedream service initialized with API URL: {self.api_url}")
            else:
                logger.warning(f"⚠️ Freepik Seedream service initialized but API key not configured")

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

    async def create_image_task(
        self,
        prompt: str,
        aspect_ratio: str = "square_1_1",
        guidance_scale: float = 2.5,
        seed: Optional[int] = None,
        webhook_url: Optional[str] = None,
    ) -> str:
        """
        Create Freepik Seedream v4 image generation task
        
        Args:
            prompt: Text prompt for image generation
            aspect_ratio: Aspect ratio (square_1_1, widescreen_16_9, social_story_9_16, etc.)
            guidance_scale: Controls prompt alignment (0-20, default 2.5)
            seed: Random seed for reproducibility (0-2147483647)
            webhook_url: Optional webhook for async notifications
        
        Returns:
            str: Task ID for polling status
            
        Raises:
            ValueError: If API not configured
            Exception: If API request fails
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured")

        endpoint = f"{self.api_url}/v1/ai/text-to-image/seedream-v4"
        
        # Build payload
        payload = {
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "guidance_scale": guidance_scale,
        }
        
        # Add optional parameters
        if seed is not None:
            payload["seed"] = seed
        if webhook_url:
            payload["webhook_url"] = webhook_url

        logger.info(f"🎨 Creating Seedream v4 task: {prompt[:100]}...")
        logger.debug(f"   Aspect ratio: {aspect_ratio}, Guidance: {guidance_scale}")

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
                        logger.success(f"✅ Seedream v4 task created: {task_id}")
                        return task_id
                    else:
                        raise Exception("No task_id in response from Freepik Seedream v4")
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Seedream v4 task creation failed: HTTP {response.status}")
                    raise Exception(f"Failed to create Seedream v4 task: HTTP {response.status} - {error_text}")

    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        Get the status of a Seedream v4 generation task
        
        Args:
            task_id: The task ID returned from create_image_task
            
        Returns:
            Dict with task status and data:
            {
                "task_id": "...",
                "status": "CREATED" | "IN_PROGRESS" | "COMPLETED" | "FAILED",
                "generated": ["url1", "url2"]  # Only present when COMPLETED
            }
            
        Raises:
            Exception: If API request fails
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured")

        endpoint = f"{self.api_url}/v1/ai/text-to-image/seedream-v4/{task_id}"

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
        max_attempts: int = 150,
        interval: float = 2.0,
        progress_callback: Optional[Callable[[str, int], CoroutineABC[Any, Any, None]]] = None,
    ) -> Dict[str, Any]:
        """
        Poll for task completion with retry logic
        
        Args:
            task_id: The task ID to poll
            max_attempts: Maximum number of poll attempts (default 150 = 5 minutes)
            interval: Seconds between polls (default 2.0)
            progress_callback: Optional callback function(status, progress) for progress updates
            
        Returns:
            Dict with result URLs and status:
            {
                "result_urls": ["url1", "url2"],
                "status": "succeeded"
            }
            
        Raises:
            Exception: If task fails or timeout occurs
        """
        logger.info(f"⏳ Polling for Seedream v4 task completion: {task_id}")
        logger.debug(f"   Max attempts: {max_attempts}, Interval: {interval}s")

        for attempt in range(max_attempts):
            try:
                task_data = await self.get_task_status(task_id)
                status = task_data.get('status')

                # Calculate progress percentage (0-90, leaving 10% for download)
                progress = min(90, int((attempt / max_attempts) * 90))
                
                # Send progress update if callback provided
                if progress_callback:
                    try:
                        await progress_callback(status, progress)
                    except Exception as e:
                        logger.debug(f"   Progress callback error: {e}")

                if status == 'COMPLETED':
                    generated = task_data.get('generated', [])
                    if generated and len(generated) > 0:
                        logger.success(f"✅ Seedream v4 task completed: {len(generated)} image(s) generated")
                        # Send final progress update
                        if progress_callback:
                            try:
                                await progress_callback('completed', 95)
                            except:
                                pass
                        return {"result_urls": generated, "status": "succeeded"}
                    else:
                        raise Exception("Task completed but no image URLs found")
                        
                elif status == 'FAILED':
                    error_msg = task_data.get('error', 'Unknown error')
                    logger.error(f"❌ Seedream v4 task failed: {error_msg}")
                    # Send error progress update
                    if progress_callback:
                        try:
                            await progress_callback('failed', 0)
                        except:
                            pass
                    raise Exception(f"Task failed: {error_msg}")
                    
                elif status in ['CREATED', 'IN_PROGRESS']:
                    # Still processing - continue polling
                    if attempt % 10 == 0:  # Log progress every 20 seconds
                        logger.info(f"   Status: {status} (attempt {attempt + 1}/{max_attempts}, {progress}%)")
                    await asyncio.sleep(interval)
                    continue
                    
                else:
                    logger.warning(f"⚠️ Unknown status: {status}")
                    await asyncio.sleep(interval)
                    continue
                    
            except Exception as e:
                # Log but continue polling unless it's the last attempt
                if attempt < max_attempts - 1:
                    logger.warning(f"   Polling error (attempt {attempt + 1}): {e}")
                    await asyncio.sleep(interval)
                    continue
                else:
                    # Send error progress update
                    if progress_callback:
                        try:
                            await progress_callback('error', 0)
                        except:
                            pass
                    raise

        # Send timeout progress update
        if progress_callback:
            try:
                await progress_callback('timeout', 0)
            except:
                pass
        raise Exception(f"Task polling timeout after {max_attempts} attempts ({max_attempts * interval}s)")

    async def create_edit_task(
        self,
        prompt: str,
        reference_images: List[str],
        aspect_ratio: str = "square_1_1",
        guidance_scale: float = 2.5,
        seed: Optional[int] = None,
        webhook_url: Optional[str] = None,
    ) -> str:
        """
        Create Seedream v4 edit task with reference images
        
        Args:
            prompt: Text prompt for image editing/generation
            reference_images: List of base64 encoded images or URLs
            aspect_ratio: Aspect ratio for output
            guidance_scale: Controls prompt alignment (0-20)
            seed: Random seed for reproducibility
            webhook_url: Optional webhook for async notifications
            
        Returns:
            str: Task ID for polling status
            
        Raises:
            ValueError: If API not configured or invalid input
            Exception: If API request fails
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured")

        if not reference_images or len(reference_images) == 0:
            raise ValueError("At least one reference image is required for edit task")

        endpoint = f"{self.api_url}/v1/ai/text-to-image/seedream-v4-edit"
        
        payload = {
            "prompt": prompt,
            "reference_images": reference_images,
            "aspect_ratio": aspect_ratio,
            "guidance_scale": guidance_scale,
        }
        
        if seed is not None:
            payload["seed"] = seed
        if webhook_url:
            payload["webhook_url"] = webhook_url

        logger.info(f"🎨 Creating Seedream v4 edit task with {len(reference_images)} reference(s)")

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
                        logger.success(f"✅ Seedream v4 edit task created: {task_id}")
                        return task_id
                    else:
                        raise Exception("No task_id in response from Freepik Seedream v4 Edit")
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Seedream v4 edit task creation failed: HTTP {response.status}")
                    raise Exception(f"Failed to create Seedream v4 edit task: HTTP {response.status} - {error_text}")

    async def generate_image(
        self,
        prompt: str,
        aspect_ratio: str = "square_1_1",
        guidance_scale: float = 2.5,
        seed: Optional[int] = None,
        reference_images: Optional[List[str]] = None,
        progress_callback: Optional[Callable[[str, int], CoroutineABC[Any, Any, None]]] = None,
    ) -> Dict[str, Any]:
        """
        Complete orchestration: Create task, poll for completion, return result
        
        This is the main method to use for image generation. It handles the full workflow:
        1. Create image task (or edit task if reference_images provided)
        2. Poll for completion
        3. Return final result with image URLs
        
        Args:
            prompt: Text prompt for image generation
            aspect_ratio: Aspect ratio (square_1_1, widescreen_16_9, etc.)
            guidance_scale: Controls prompt alignment (0-20, default 2.5)
            seed: Random seed for reproducibility
            reference_images: Optional list of reference images for editing
            
        Returns:
            Dict with result URLs:
            {
                "result_urls": ["https://...", ...],
                "status": "succeeded"
            }
            
        Raises:
            ValueError: If API not configured
            Exception: If generation fails
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured")

        # Step 1: Create task (edit or standard)
        if reference_images and len(reference_images) > 0:
            task_id = await self.create_edit_task(
                prompt=prompt,
                reference_images=reference_images,
                aspect_ratio=aspect_ratio,
                guidance_scale=guidance_scale,
                seed=seed,
            )
        else:
            task_id = await self.create_image_task(
                prompt=prompt,
                aspect_ratio=aspect_ratio,
                guidance_scale=guidance_scale,
                seed=seed,
            )

        if not task_id:
            raise Exception("Failed to create Seedream v4 task")

        # Step 2: Wait for completion with progress updates
        result = await self.poll_for_completion(task_id, progress_callback=progress_callback)
        if not result:
            raise Exception("Seedream v4 generation failed")

        if result.get('error'):
            raise Exception(f"Seedream v4 generation failed: {result['error']}")

        if not result.get('result_urls'):
            raise Exception("No result URLs found in Seedream v4 response")

        logger.success(f"🎉 Seedream v4 generation completed: {len(result['result_urls'])} image(s)")
        return result

    def is_configured(self) -> bool:
        """
        Check if the service is correctly configured with API key
        
        Returns:
            bool: True if API key is configured
        """
        return self._is_configured()

