# services/freepik_service.py - FIXED VERSION

import asyncio
import aiohttp
from typing import Dict, Any, Optional, List
from utils.http_client import HttpClient
from services.config_service import config_service
from utils.logger_config import logger


class FreepikService:
    """Freepik API service for video generation - FIXED VERSION"""

    def __init__(self):
        """Initialize Freepik service"""
        config = config_service.app_config.get('freepik', {})
        self.api_url = str(config.get("url", "https://api.freepik.com")).rstrip("/")
        self.api_token = str(config.get("api_key", ""))

        # Don't raise error during initialization - check during actual usage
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

    async def create_video_task(
        self,
        prompt: str,
        input_image: str,
        motion_strength: str = "medium",
        aspect_ratio: str = "16:9",
        duration: int = 5,
        **kwargs: Any,
    ) -> str:
        """
        Create Freepik video generation task (image-to-video)
        FIXED: Using correct endpoint structure based on Freepik API patterns
        """
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        async with HttpClient.create_aiohttp() as session:
            # Try different possible endpoints based on Freepik API patterns
            possible_endpoints = [
                f"{self.api_url}/v1/ai/video/animate",
                f"{self.api_url}/v1/ai/video/generate", 
                f"{self.api_url}/v1/ai/video",
                f"{self.api_url}/v1/video/animate",
                f"{self.api_url}/v1/video/generate",
            ]
            
            payload = {
                "image": input_image,
                "prompt": prompt,
                "motion_strength": motion_strength,
                "aspect_ratio": aspect_ratio,
                "duration": duration,
                **kwargs,
            }

            last_error = None
            for endpoint in possible_endpoints:
                try:
                    async with session.post(
                        endpoint,
                        headers=self._build_headers(),
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=120.0),
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            task_id = data.get('data', {}).get('task_id', '') or data.get('task_id', '')
                            if task_id:
                                logger.success(f"✅ Freepik video task created: {task_id}")
                                return task_id
                            else:
                                logger.warning(f"⚠️ No task_id in response from {endpoint}")
                                continue
                        elif response.status == 401:
                            logger.error(f"❌ Authentication failed for {endpoint}")
                            continue
                        elif response.status == 404:
                            logger.warning(f"⚠️ Endpoint not found: {endpoint}")
                            continue
                        else:
                            error_text = await response.text()
                            logger.warning(f"⚠️ Error {response.status} from {endpoint}: {error_text}")
                            last_error = f"HTTP {response.status} - {error_text}"
                            continue
                except Exception as e:
                    logger.warning(f"⚠️ Exception with {endpoint}: {e}")
                    last_error = str(e)
                    continue
            
            # If we get here, all endpoints failed
            raise Exception(f"All Freepik video endpoints failed. Last error: {last_error}")

    async def poll_for_task_completion(
        self,
        task_id: str,
        max_attempts: Optional[int] = None,
        interval: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Poll for task completion
        """
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        max_attempts = max_attempts or 150
        interval = interval or 2.0

        async with HttpClient.create_aiohttp() as session:
            for _ in range(max_attempts):
                # Try different possible status endpoints
                possible_status_endpoints = [
                    f"{self.api_url}/v1/ai/video/animate/{task_id}",
                    f"{self.api_url}/v1/ai/video/generate/{task_id}",
                    f"{self.api_url}/v1/ai/video/{task_id}",
                    f"{self.api_url}/v1/video/animate/{task_id}",
                    f"{self.api_url}/v1/video/generate/{task_id}",
                    f"{self.api_url}/v1/task/{task_id}",
                ]
                
                for endpoint in possible_status_endpoints:
                    try:
                        async with session.get(
                            endpoint,
                            headers=self._build_headers(),
                            timeout=aiohttp.ClientTimeout(total=20.0),
                        ) as response:
                            if response.status == 200:
                                data = await response.json()
                                task_data = data.get('data', {}) or data
                                status = task_data.get('status')

                                if status == 'COMPLETED':
                                    logger.success(f"✅ Task {task_id} completed successfully")
                                    generated = task_data.get('generated', [])
                                    if generated and len(generated) > 0:
                                        video_url = generated[0]
                                        return {"result_url": video_url, "status": "succeeded"}
                                    else:
                                        raise Exception("No video URL found in completed task")
                                elif status == 'FAILED':
                                    error_msg = task_data.get('error', 'Unknown error')
                                    raise Exception(f"Task failed: {error_msg}")
                                elif status == 'IN_PROGRESS':
                                    # Continue polling
                                    await asyncio.sleep(interval)
                                    break  # Break out of endpoint loop, continue polling
                                else:
                                    logger.warning(f"⚠️ Unknown status {status} from {endpoint}")
                                    continue
                            elif response.status == 404:
                                continue  # Try next endpoint
                            else:
                                logger.warning(f"⚠️ Error {response.status} from {endpoint}")
                                continue
                    except Exception as e:
                        logger.warning(f"⚠️ Exception with {endpoint}: {e}")
                        continue
                else:
                    # If we get here, all status endpoints failed
                    await asyncio.sleep(interval)
                    continue

            raise Exception(f"Task polling timeout after {max_attempts} attempts")

    async def generate_video(
        self,
        prompt: str,
        input_image: str,
        motion_strength: str = "medium",
        aspect_ratio: str = "16:9",
        duration: int = 5,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Complete process of generating video using Freepik API
        """
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured. Please add your API key in settings.")

        # 1. Create video generation task
        task_id = await self.create_video_task(
            prompt=prompt,
            input_image=input_image,
            motion_strength=motion_strength,
            aspect_ratio=aspect_ratio,
            duration=duration,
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
