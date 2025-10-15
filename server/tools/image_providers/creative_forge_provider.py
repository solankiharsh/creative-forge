import os
import traceback
import asyncio
from typing import Optional, List, Any, Dict
from pydantic import BaseModel
from openai.types import Image
from .image_base_provider import ImageProviderBase
from ..utils.image_utils import get_image_info_and_save, generate_image_id
from services.config_service import FILES_DIR
from utils.http_client import HttpClient
from services.config_service import config_service
from utils.logger_config import logger
from services.freepik_seedream_service import FreepikSeedreamService


class CreativeForgeJaazImagesResponse(BaseModel):
    """Image response class, Creative Forge API return format, consistent with OpenAI"""

    created: int
    """The Unix timestamp (in seconds) of when the image was created."""

    data: Optional[List[Image]] = None
    """The list of generated images."""


class TaskSearchResponse(BaseModel):
    """Task search response model"""

    success: bool
    data: Dict[str, Any]


class CreativeForgeImageProvider(ImageProviderBase):
    """
    Creative Forge image generation provider implementation
    Now powered by Freepik Seedream v4 for high-quality image generation
    """

    # Aspect ratio mapping: Our format → Freepik format
    ASPECT_RATIO_MAP = {
        "1:1": "square_1_1",
        "16:9": "widescreen_16_9",
        "9:16": "social_story_9_16",
        "4:3": "classic_4_3",
        "3:4": "traditional_3_4",
        "2:3": "portrait_2_3",
        "3:2": "standard_3_2",
        "4:5": "traditional_3_4",  # Map to closest supported ratio
        "5:4": "classic_4_3",  # Map to closest supported ratio
        "21:9": "widescreen_16_9",  # Map to closest supported ratio
    }

    def __init__(self):
        """Initialize Creative Forge provider with Freepik Seedream service"""
        super().__init__()
        self.freepik_service = FreepikSeedreamService()

    def _map_aspect_ratio(self, aspect_ratio: str) -> str:
        """
        Map our aspect ratio format to Freepik Seedream v4 format
        
        Args:
            aspect_ratio: Our aspect ratio format (e.g., "1:1", "16:9")
            
        Returns:
            str: Freepik aspect ratio format (e.g., "square_1_1", "widescreen_16_9")
        """
        # Normalize input (handle variations like "16/9" or "16 : 9")
        normalized = aspect_ratio.replace("/", ":").replace(" ", "")
        
        # Look up in mapping
        mapped = self.ASPECT_RATIO_MAP.get(normalized)
        
        if not mapped:
            logger.warning(
                f"⚠️  Unknown aspect ratio '{aspect_ratio}', defaulting to square_1_1"
            )
            return "square_1_1"
        
        logger.debug(f"📐 Aspect ratio mapped: {aspect_ratio} → {mapped}")
        return mapped

    def _build_url(self) -> str:
        """Build request URL"""
        config = config_service.app_config.get('creativeforge', {})
        api_url = str(config.get("url", "")).rstrip("/")
        api_token = str(config.get("api_key", ""))

        if not api_url:
            raise ValueError("Creative Forge API URL is not configured")
        if not api_token:
            raise ValueError("Creative Forge API token is not configured")
        if api_url.rstrip('/').endswith('/api/v1'):
            return f"{api_url.rstrip('/')}/image/generations"
        else:
            return f"{api_url.rstrip('/')}/api/v1/image/generations"

    def _build_search_url(self) -> str:
        """Build task search URL"""
        config = config_service.app_config.get('creativeforge', {})
        api_url = str(config.get("url", "")).rstrip("/")

        if api_url.rstrip('/').endswith('/api/v1'):
            return f"{api_url.rstrip('/')}/task/search"
        else:
            return f"{api_url.rstrip('/')}/api/v1/task/search"

    def _build_headers(self) -> Dict[str, str]:
        config = config_service.app_config.get('creativeforge', {})
        api_token = str(config.get("api_key", ""))

        """Build request headers"""
        return {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
        }

    async def _search_cloud_task(self, prompt: str) -> Optional[Dict[str, Any]]:
        """
        Search for existing cloud task

        Args:
            prompt: The generation prompt

        Returns:
            Task data if found and succeeded, None otherwise
        """
        try:
            url = self._build_search_url()
            headers = self._build_headers()

            search_data = {
                "prompt": prompt,
                "type": 'image',
            }

            async with HttpClient.create_aiohttp() as session:
                async with session.post(
                    url, headers=headers, json=search_data
                ) as response:
                    if response.status != 200:
                        logger.warning(f'🦄 Task search failed: HTTP {response.status}')
                        return None

                    json_data = await response.json()
                    if json_data.get('success') and json_data.get('data', {}).get(
                        'found'
                    ):
                        task = json_data['data']['task']
                        logger.info(
                            f'🦄 Found cloud task: {task.get("id")}, status: {task.get("status")}'
                        )
                        return task

                    return None

        except Exception as e:
            logger.error(f'🦄 Error searching cloud task: {e}')
            return None

    async def _wait_for_task_completion(
        self, prompt: str, max_wait_time: int = 300
    ) -> Optional[Dict[str, Any]]:
        """
        Wait for cloud task to complete

        Args:
            prompt: The generation prompt
            model: The model used
            max_wait_time: Maximum wait time in seconds

        Returns:
            Task data if succeeded, None otherwise
        """
        start_time = asyncio.get_event_loop().time()
        no_task_retry_count = 0
        max_no_task_retries = 5

        while True:
            task = await self._search_cloud_task(prompt)

            if not task:
                no_task_retry_count += 1
                if no_task_retry_count <= max_no_task_retries:
                    logger.info(
                        f'🦄 No cloud task found, retrying ({no_task_retry_count}/{max_no_task_retries})...'
                    )
                    await asyncio.sleep(3)
                    continue
                else:
                    logger.warning('🦄 No cloud task found after 5 retries')
                    return None

            # Reset retry count when task is found
            no_task_retry_count = 0

            status = task.get('status')
            logger.info(f'🦄 Cloud task status: {status}')

            if status == 'succeeded':
                logger.success('🦄 Cloud task completed successfully')
                return task
            elif status == 'failed':
                logger.error('🦄 Cloud task failed')
                return None
            elif status == 'processing':
                # Check if we've exceeded max wait time
                elapsed = asyncio.get_event_loop().time() - start_time
                if elapsed > max_wait_time:
                    logger.warning(
                        f'🦄 Timeout waiting for cloud task completion ({max_wait_time}s)'
                    )
                    return None

                logger.debug('🦄 Cloud task still processing, waiting 2 seconds...')
                await asyncio.sleep(2)
            else:
                logger.warning(f'🦄 Unknown cloud task status: {status}')
                return None

    async def _process_cloud_task_result(
        self, task: Dict[str, Any], metadata: Optional[Dict[str, Any]] = None
    ) -> tuple[str, int, int, str]:
        """
        Process cloud task result and download image

        Args:
            task: Task data from cloud
            metadata: Optional metadata

        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
        """
        result_url = task.get('result_url')
        if not result_url:
            raise Exception('No result_url found in cloud task')

        logger.info(f'🦄 Using cloud task result: {result_url}')

        # Download and save the image from cloud result
        image_id = generate_image_id()
        mime_type, width, height, extension = await get_image_info_and_save(
            str(result_url), os.path.join(FILES_DIR, f'{image_id}'), metadata=metadata
        )

        filename = f'{image_id}.{extension}'
        return mime_type, width, height, filename

    async def _make_request(
        self, url: str, headers: Dict[str, str], data: Dict[str, Any]
    ) -> CreativeForgeJaazImagesResponse:
        """
        Send HTTP request and handle response

        Returns:
            CreativeForgeJaazImagesResponse: Creative Forge compatible image response object
        """
        async with HttpClient.create_aiohttp() as session:
            logger.debug(
                f'🦄 Creative Forge API request: {url}, model: {data["model"]}, prompt: {data["prompt"]}'
            )

            async with session.post(url, headers=headers, json=data) as response:
                if response.status != 200:
                    error_text = await response.text()
                    error_msg = f"HTTP {response.status}: {error_text}"
                    logger.error(f'🦄 Creative Forge API error: {error_msg}')
                    raise Exception(f'Image generation failed: {error_msg}')

                # Parse JSON data
                json_data = await response.json()
                logger.debug('🦄 Creative Forge API response', json_data)

                return CreativeForgeJaazImagesResponse(**json_data)

    async def _process_response(
        self,
        res: CreativeForgeJaazImagesResponse,
        error_prefix: str = "Creative Forge",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> tuple[str, int, int, str]:
        """
        Process ImagesResponse and save image

        Args:
            res: OpenAI ImagesResponse object
            error_prefix: Error message prefix

        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
        """
        if res.data and len(res.data) > 0:
            image_data = res.data[0]
            if hasattr(image_data, 'url') and image_data.url:
                image_url = image_data.url
                image_id = generate_image_id()
                mime_type, width, height, extension = await get_image_info_and_save(
                    image_url, os.path.join(FILES_DIR, f'{image_id}'), metadata=metadata
                )

                filename = f'{image_id}.{extension}'
                return mime_type, width, height, filename

        # If no valid image data found
        raise Exception(
            f'{error_prefix} image generation failed: No valid image data in response'
        )

    async def generate(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str = "1:1",
        input_images: Optional[list[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> tuple[str, int, int, str]:
        """
        Generate image using Creative Forge API service
        Supports both Replicate format and OpenAI format models

        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
        """
        # Check if it's an OpenAI model
        if model.startswith('openai/'):
            return await self._generate_openai_image(
                prompt=prompt,
                model=model,
                input_images=input_images,
                aspect_ratio=aspect_ratio,
                metadata=metadata,
                **kwargs,
            )

        # Replicate compatible logic
        return await self._generate_replicate_image(
            prompt=prompt,
            model=model,
            aspect_ratio=aspect_ratio,
            input_images=input_images,
            metadata=metadata,
            **kwargs,
        )

    async def _generate_replicate_image(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str = "1:1",
        input_images: Optional[list[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> tuple[str, int, int, str]:
        """
        Generate image using Freepik Seedream v4 API
        (Previously used Replicate format, now uses Freepik)
        """
        try:
            # Check if Freepik is configured
            if not self.freepik_service.is_configured():
                logger.warning("⚠️  Freepik not configured, attempting fallback to cloud task...")
                return await self._fallback_to_cloud_task(prompt, metadata)

            # Map aspect ratio to Freepik format
            freepik_aspect_ratio = self._map_aspect_ratio(aspect_ratio)
            
            logger.info(f"🎨 Generating image with Freepik Seedream v4")
            logger.debug(f"   Prompt: {prompt[:100]}...")
            logger.debug(f"   Aspect ratio: {freepik_aspect_ratio}")
            logger.debug(f"   Model: {model}")

            # Check if we have reference images for edit mode
            reference_images = None
            if input_images and len(input_images) > 0:
                logger.info(f"🖼️  Using {len(input_images)} reference image(s) for generation")
                reference_images = input_images

            # Call Freepik Seedream service
            result = await self.freepik_service.generate_image(
                prompt=prompt,
                aspect_ratio=freepik_aspect_ratio,
                guidance_scale=2.5,  # Default guidance
                seed=None,  # Random seed
                reference_images=reference_images,
            )

            # result = {"result_urls": ["https://..."], "status": "succeeded"}
            if not result or result.get('status') != 'succeeded':
                raise Exception("Freepik Seedream generation failed")

            result_urls = result.get('result_urls', [])
            if not result_urls or len(result_urls) == 0:
                raise Exception("No image URLs returned from Freepik Seedream")

            # Download and save the generated image
            image_url = result_urls[0]  # Take first image
            logger.success(f"✅ Freepik Seedream v4 generation completed: {image_url}")

            image_id = generate_image_id()
            mime_type, width, height, extension = await get_image_info_and_save(
                image_url, os.path.join(FILES_DIR, f'{image_id}'), metadata=metadata
            )

            filename = f'{image_id}.{extension}'
            logger.info(f"💾 Image saved: {filename} ({width}x{height})")
            return mime_type, width, height, filename

        except Exception as e:
            logger.error(f'❌ Error generating image with Freepik Seedream: {e}')
            logger.exception("Full exception details:")

            # Attempt cloud task fallback on any error
            logger.info('🦄 Attempting cloud task fallback...')
            return await self._fallback_to_cloud_task(prompt, metadata)

    async def _fallback_to_cloud_task(
        self, prompt: str, metadata: Optional[Dict[str, Any]] = None
    ) -> tuple[str, int, int, str]:
        """
        Fallback to Creative Forge cloud task when Freepik fails
        
        Args:
            prompt: Generation prompt
            metadata: Optional metadata
            
        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
            
        Raises:
            Exception: If fallback also fails
        """
        try:
            task = await self._wait_for_task_completion(prompt)
            if task:
                logger.success('🦄 Successfully recovered using cloud task')
                return await self._process_cloud_task_result(task, metadata)
            else:
                logger.error('🦄 No cloud task available for recovery')
                raise Exception("Both Freepik Seedream and cloud task fallback failed")
        except Exception as fallback_error:
            logger.error(f'🦄 Cloud task fallback failed: {fallback_error}')
            raise Exception(f"Image generation failed: {fallback_error}")

    async def _generate_openai_image(
        self,
        prompt: str,
        model: str,
        input_images: Optional[list[str]] = None,
        aspect_ratio: str = "1:1",
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> tuple[str, int, int, str]:
        """
        Generate image using Freepik Seedream v4 API
        (Previously used OpenAI format, now uses Freepik)
        
        Note: For OpenAI models requested through Creative Forge, we now use
        Freepik Seedream v4 which provides high-quality results.

        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
        """
        try:
            # Check if Freepik is configured
            if not self.freepik_service.is_configured():
                logger.warning("⚠️  Freepik not configured, attempting fallback to cloud task...")
                enhanced_prompt = f"{prompt} Aspect ratio: {aspect_ratio}"
                return await self._fallback_to_cloud_task(enhanced_prompt, metadata)

            # Map aspect ratio to Freepik format
            freepik_aspect_ratio = self._map_aspect_ratio(aspect_ratio)
            
            # Enhance prompt with aspect ratio context
            enhanced_prompt = f"{prompt} Aspect ratio: {aspect_ratio}"
            
            logger.info(f"🎨 Generating OpenAI-style image with Freepik Seedream v4")
            logger.debug(f"   Prompt: {enhanced_prompt[:100]}...")
            logger.debug(f"   Aspect ratio: {freepik_aspect_ratio}")

            # Check if we have reference images
            reference_images = None
            if input_images and len(input_images) > 0:
                logger.info(f"🖼️  Using {len(input_images)} reference image(s)")
                reference_images = input_images

            # Call Freepik Seedream service
            result = await self.freepik_service.generate_image(
                prompt=enhanced_prompt,
                aspect_ratio=freepik_aspect_ratio,
                guidance_scale=2.5,
                seed=None,
                reference_images=reference_images,
            )

            if not result or result.get('status') != 'succeeded':
                raise Exception("Freepik Seedream generation failed")

            result_urls = result.get('result_urls', [])
            if not result_urls or len(result_urls) == 0:
                raise Exception("No image URLs returned from Freepik Seedream")

            # Download and save the generated image
            image_url = result_urls[0]
            logger.success(f"✅ Freepik Seedream v4 generation completed: {image_url}")

            image_id = generate_image_id()
            mime_type, width, height, extension = await get_image_info_and_save(
                image_url, os.path.join(FILES_DIR, f'{image_id}'), metadata=metadata
            )

            filename = f'{image_id}.{extension}'
            logger.info(f"💾 Image saved: {filename} ({width}x{height})")
            return mime_type, width, height, filename

        except Exception as e:
            logger.error(f'❌ Error generating OpenAI-style image with Freepik: {e}')
            logger.exception("Full exception details:")

            # Attempt cloud task fallback
            logger.info('🦄 Attempting cloud task fallback...')
            enhanced_prompt = f"{prompt} Aspect ratio: {aspect_ratio}"
            return await self._fallback_to_cloud_task(enhanced_prompt, metadata)
