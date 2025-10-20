"""
Freepik Gemini 2.5 Flash Image Generation Service
Handles API interactions with Freepik's Gemini 2.5 Flash image generation API
"""

import asyncio
import aiohttp
from typing import Dict, Any, Optional, List
from utils.http_client import HttpClient
from services.config_service import config_service
from utils.logger_config import logger


class FreepikGeminiService:
    """
    Freepik Gemini 2.5 Flash API service for image generation
    
    Endpoints:
    - POST /v1/ai/gemini-2-5-flash-image-preview - Create generation task
    - GET /v1/ai/gemini-2-5-flash-image-preview/{task-id} - Get task status
    
    Task Status Flow:
    CREATED → IN_PROGRESS → COMPLETED (with image URLs)
                          → FAILED (with error message)
    """

    def __init__(self):
        """Initialize Freepik Gemini service with lazy config loading"""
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
                logger.info(f"✅ Freepik Gemini service initialized with API URL: {self.api_url}")
            else:
                logger.warning(f"⚠️ Freepik Gemini service initialized but API key not configured")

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

    async def create_task(
        self,
        prompt: str,
        reference_images: Optional[List[str]] = None,
        webhook_url: Optional[str] = None,
    ) -> str:
        """
        Create Freepik Gemini 2.5 Flash image generation task
        
        Args:
            prompt: Text prompt for image generation
            reference_images: Optional list of reference images (base64 or URLs)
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

        endpoint = f"{self.api_url}/v1/ai/gemini-2-5-flash-image-preview"
        
        # Build payload
        payload = {
            "prompt": prompt,
        }
        
        # Add optional parameters
        if reference_images and len(reference_images) > 0:
            payload["reference_images"] = reference_images
        if webhook_url:
            payload["webhook_url"] = webhook_url

        logger.info(f"🎨 Creating Gemini 2.5 Flash task: {prompt[:100]}...")
        if reference_images:
            logger.debug(f"   With {len(reference_images)} reference image(s)")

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
                        logger.success(f"✅ Gemini 2.5 Flash task created: {task_id}")
                        return task_id
                    else:
                        raise Exception("No task_id in response from Freepik Gemini 2.5 Flash")
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Gemini 2.5 Flash task creation failed: HTTP {response.status}")
                    raise Exception(f"Failed to create Gemini 2.5 Flash task: HTTP {response.status} - {error_text}")

    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        Get the status of a Gemini 2.5 Flash generation task
        
        Args:
            task_id: The task ID returned from create_task
            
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

        endpoint = f"{self.api_url}/v1/ai/gemini-2-5-flash-image-preview/{task_id}"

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
    ) -> Dict[str, Any]:
        """
        Poll for task completion with retry logic
        
        Args:
            task_id: The task ID to poll
            max_attempts: Maximum number of poll attempts (default 150 = 5 minutes)
            interval: Seconds between polls (default 2.0)
            
        Returns:
            Dict with result URLs and status:
            {
                "result_urls": ["url1", "url2"],
                "status": "succeeded"
            }
            
        Raises:
            Exception: If task fails or timeout occurs
        """
        logger.info(f"⏳ Polling for Gemini 2.5 Flash task completion: {task_id}")
        logger.debug(f"   Max attempts: {max_attempts}, Interval: {interval}s")

        for attempt in range(max_attempts):
            try:
                task_data = await self.get_task_status(task_id)
                status = task_data.get('status')

                if status == 'COMPLETED':
                    generated = task_data.get('generated', [])
                    if generated and len(generated) > 0:
                        logger.success(f"✅ Gemini 2.5 Flash task completed: {len(generated)} image(s) generated")
                        return {"result_urls": generated, "status": "succeeded"}
                    else:
                        raise Exception("Task completed but no image URLs found")
                        
                elif status == 'FAILED':
                    error_msg = task_data.get('error', 'Unknown error')
                    logger.error(f"❌ Gemini 2.5 Flash task failed: {error_msg}")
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

    async def generate_image(
        self,
        prompt: str,
        reference_images: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Complete orchestration: Create task, poll for completion, return result
        
        This is the main method to use for image generation. It handles the full workflow:
        1. Create image task
        2. Poll for completion
        3. Return final result with image URLs
        
        Args:
            prompt: Text prompt for image generation
            reference_images: Optional list of reference images (base64 or URLs)
            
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

        # Step 1: Create task
        task_id = await self.create_task(
            prompt=prompt,
            reference_images=reference_images,
        )

        if not task_id:
            raise Exception("Failed to create Gemini 2.5 Flash task")

        # Step 2: Wait for completion
        result = await self.poll_for_completion(task_id)
        if not result:
            raise Exception("Gemini 2.5 Flash generation failed")

        if result.get('error'):
            raise Exception(f"Gemini 2.5 Flash generation failed: {result['error']}")

        if not result.get('result_urls'):
            raise Exception("No result URLs found in Gemini 2.5 Flash response")

        logger.success(f"🎉 Gemini 2.5 Flash generation completed: {len(result['result_urls'])} image(s)")
        return result

    def is_configured(self) -> bool:
        """
        Check if the service is correctly configured with API key
        
        Returns:
            bool: True if API key is configured
        """
        return self._is_configured()

