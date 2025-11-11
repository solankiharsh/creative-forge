"""
Unified Freepik Image Generation and Manipulation Service
Handles all Freepik image generation models (Imagen3, Seedream v4, Gemini 2.5 Flash) 
and image manipulation operations (remove background, upscale, expand) using a consistent pattern
"""

import asyncio
import aiohttp
import base64
import uuid
from typing import Dict, Any, Optional, List, Callable, Coroutine
from collections.abc import Coroutine as CoroutineABC
from utils.http_client import HttpClient
from services.config_service import config_service
from services.storage_service import storage_service
from utils.logger_config import logger
import httpx


class FreepikUnifiedService:
    """
    Unified Freepik API service for all image generation models
    
    Supported Models:
    - imagen3: Freepik Imagen3 text-to-image
    - seedream-v4: Freepik Seedream v4 text-to-image
    - seedream-v4-edit: Freepik Seedream v4 with reference images
    - gemini-2-5-flash: Freepik Gemini 2.5 Flash image preview
    
    All models follow the same pattern:
    1. Create task (POST to endpoint)
    2. Poll for completion (GET status endpoint)
    3. Return result URLs
    """

    # Model endpoint mappings
    MODEL_ENDPOINTS = {
        'imagen3': {
            'create': '/v1/ai/text-to-image/imagen3',
            'status': '/v1/ai/text-to-image/imagen3',
            'create_edit': None,  # Imagen3 doesn't support editing
        },
        'seedream-v4': {
            'create': '/v1/ai/text-to-image/seedream-v4',
            'status': '/v1/ai/text-to-image/seedream-v4',
            'create_edit': '/v1/ai/text-to-image/seedream-v4-edit',
        },
        'gemini-2-5-flash': {
            'create': '/v1/ai/gemini-2-5-flash-image-preview',
            'status': '/v1/ai/gemini-2-5-flash-image-preview',
            'create_edit': None,  # Gemini uses reference_images in create endpoint
        },
    }

    def __init__(self):
        """Initialize Freepik unified service with lazy config loading"""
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
                logger.info(f"✅ Freepik unified service initialized with API URL: {self.api_url}")
            else:
                logger.warning(f"⚠️ Freepik unified service initialized but API key not configured")

    def _is_configured(self) -> bool:
        """Check if Freepik API is configured"""
        self._ensure_config_loaded()
        return bool(self.api_url and self.api_token)

    def _build_headers(self) -> Dict[str, str]:
        """Build request headers with Freepik API key"""
        self._ensure_config_loaded()
        if not self.api_token:
            raise ValueError("Freepik API key is not configured. Please add your API key in config.toml")
        return {
            "x-freepik-api-key": self.api_token,
            "Content-Type": "application/json",
        }

    def _get_endpoints(self, model: str) -> Dict[str, str]:
        """Get endpoints for a specific model"""
        model_key = model.lower().replace('_', '-')
        endpoints = self.MODEL_ENDPOINTS.get(model_key)
        if not endpoints:
            raise ValueError(f"Unsupported model: {model}. Supported models: {list(self.MODEL_ENDPOINTS.keys())}")
        return endpoints

    async def create_task(
        self,
        model: str,
        prompt: str,
        aspect_ratio: Optional[str] = None,
        guidance_scale: Optional[float] = None,
        seed: Optional[int] = None,
        reference_images: Optional[List[str]] = None,
        num_images: int = 1,
        webhook_url: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        """
        Create image generation task for any Freepik model
        
        Args:
            model: Model name (imagen3, seedream-v4, gemini-2-5-flash)
            prompt: Text prompt for image generation
            aspect_ratio: Aspect ratio (for imagen3 and seedream-v4)
            guidance_scale: Guidance scale 0-20 (for seedream-v4)
            seed: Random seed for reproducibility
            reference_images: Optional list of reference images (for editing)
            num_images: Number of images to generate (for imagen3)
            webhook_url: Optional webhook for async notifications
            **kwargs: Additional model-specific parameters
            
        Returns:
            str: Task ID for polling status
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured")

        endpoints = self._get_endpoints(model)
        
        # Determine if this is an edit task
        is_edit = reference_images and len(reference_images) > 0
        edit_endpoint = endpoints.get('create_edit')
        
        if is_edit and edit_endpoint:
            # Use edit endpoint
            endpoint = f"{self.api_url}{edit_endpoint}"
        else:
            # Use standard create endpoint
            endpoint = f"{self.api_url}{endpoints['create']}"

        # Build payload based on model
        payload = {"prompt": prompt}
        
        # Model-specific parameters
        if model.lower() in ['imagen3']:
            payload["num_images"] = num_images
            if aspect_ratio:
                payload["aspect_ratio"] = aspect_ratio
                
        elif model.lower() in ['seedream-v4']:
            if aspect_ratio:
                payload["aspect_ratio"] = aspect_ratio
            if guidance_scale is not None:
                payload["guidance_scale"] = guidance_scale
            if seed is not None:
                payload["seed"] = seed
            if is_edit and reference_images:
                payload["reference_images"] = reference_images
                
        elif model.lower() in ['gemini-2-5-flash']:
            if reference_images:
                payload["reference_images"] = reference_images
        
        # Common optional parameters
        if webhook_url:
            payload["webhook_url"] = webhook_url
        
        # Add any additional kwargs
        payload.update(kwargs)

        logger.info(f"🎨 Creating {model} task: {prompt[:100]}...")
        if is_edit:
            logger.debug(f"   Edit mode with {len(reference_images)} reference image(s)")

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
                        logger.success(f"✅ {model} task created: {task_id}")
                        return task_id
                    else:
                        raise Exception(f"No task_id in response from Freepik {model}")
                else:
                    error_text = await response.text()
                    logger.error(f"❌ {model} task creation failed: HTTP {response.status}")
                    raise Exception(f"Failed to create {model} task: HTTP {response.status} - {error_text}")

    async def get_task_status(self, model: str, task_id: str) -> Dict[str, Any]:
        """
        Get the status of a generation task
        
        Args:
            model: Model name
            task_id: The task ID returned from create_task
            
        Returns:
            Dict with task status and data
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured")

        endpoints = self._get_endpoints(model)
        endpoint = f"{self.api_url}{endpoints['status']}/{task_id}"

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
        model: str,
        task_id: str,
        max_attempts: int = 150,
        interval: float = 2.0,
        progress_callback: Optional[Callable[[str, int], CoroutineABC[Any, Any, None]]] = None,
    ) -> Dict[str, Any]:
        """
        Poll for task completion with retry logic
        
        Args:
            model: Model name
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
        """
        logger.info(f"⏳ Polling for {model} task completion: {task_id}")
        logger.debug(f"   Max attempts: {max_attempts}, Interval: {interval}s")

        for attempt in range(max_attempts):
            try:
                task_data = await self.get_task_status(model, task_id)
                status = task_data.get('status', '').upper()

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
                        logger.success(f"✅ {model} task completed: {len(generated)} image(s) generated")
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
                    logger.error(f"❌ {model} task failed: {error_msg}")
                    # Send error progress update
                    if progress_callback:
                        try:
                            await progress_callback('failed', 0)
                        except:
                            pass
                    raise Exception(f"Task failed: {error_msg}")
                    
                elif status in ['CREATED', 'IN_PROGRESS', 'PROCESSING']:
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

    async def generate_image(
        self,
        model: str,
        prompt: str,
        aspect_ratio: Optional[str] = None,
        guidance_scale: Optional[float] = None,
        seed: Optional[int] = None,
        reference_images: Optional[List[str]] = None,
        num_images: int = 1,
        progress_callback: Optional[Callable[[str, int], CoroutineABC[Any, Any, None]]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Complete orchestration: Create task, poll for completion, return result
        
        This is the main method to use for image generation. It handles the full workflow:
        1. Create image task (or edit task if reference_images provided)
        2. Poll for completion
        3. Return final result with image URLs
        
        Args:
            model: Model name (imagen3, seedream-v4, gemini-2-5-flash)
            prompt: Text prompt for image generation
            aspect_ratio: Aspect ratio (for imagen3 and seedream-v4)
            guidance_scale: Guidance scale 0-20 (for seedream-v4, default 2.5)
            seed: Random seed for reproducibility
            reference_images: Optional list of reference images for editing
            num_images: Number of images to generate (for imagen3, default 1)
            progress_callback: Optional callback function(status, progress) for progress updates
            **kwargs: Additional model-specific parameters
            
        Returns:
            Dict with result URLs:
            {
                "result_urls": ["https://...", ...],
                "status": "succeeded"
            }
        """
        self._ensure_config_loaded()
        if not self._is_configured():
            raise ValueError("Freepik API key is not configured")

        # Step 1: Create task
        task_id = await self.create_task(
            model=model,
            prompt=prompt,
            aspect_ratio=aspect_ratio,
            guidance_scale=guidance_scale,
            seed=seed,
            reference_images=reference_images,
            num_images=num_images,
            **kwargs,
        )

        if not task_id:
            raise Exception(f"Failed to create {model} task")

        # Step 2: Wait for completion with progress updates
        result = await self.poll_for_completion(
            model=model,
            task_id=task_id,
            progress_callback=progress_callback,
        )
        
        if not result:
            raise Exception(f"{model} generation failed")

        if result.get('error'):
            raise Exception(f"{model} generation failed: {result['error']}")

        if not result.get('result_urls'):
            raise Exception(f"No result URLs found in {model} response")

        logger.success(f"🎉 {model} generation completed: {len(result['result_urls'])} image(s)")
        return result

    def is_configured(self) -> bool:
        """Check if the service is correctly configured with API key"""
        return self._is_configured()

    # =========================================================================
    # IMAGE MANIPULATION METHODS (from freepik_image_service.py)
    # =========================================================================

    async def _make_request(self, endpoint: str, data: Dict[str, Any], headers: Dict[str, str] = None) -> Dict[str, Any]:
        """Make HTTP request to Freepik API"""
        self._ensure_config_loaded()
        if not self.api_token:
            raise ValueError("Freepik API key not configured. Please add your API key in settings.")
        
        url = f"{self.api_url}/v1/ai/{endpoint}"
        default_headers = {
            'x-freepik-api-key': self.api_token,
            'Content-Type': 'application/json'
        }
        
        if headers:
            default_headers.update(headers)
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(url, json=data, headers=default_headers)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as e:
                logger.error(f"HTTP error calling Freepik API: {e}")
                raise
            except Exception as e:
                logger.error(f"Error calling Freepik API: {e}")
                raise
    
    async def _make_form_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Make form-encoded request to Freepik API"""
        self._ensure_config_loaded()
        if not self.api_token:
            raise ValueError("Freepik API key not configured")
        
        url = f"{self.api_url}/v1/ai/{endpoint}"
        headers = {
            'x-freepik-api-key': self.api_token,
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        logger.debug(f"Making form request to: {url}")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(url, data=data, headers=headers)
                logger.debug(f"Response status: {response.status_code}")
                
                if response.status_code != 200:
                    logger.error(f"Response text: {response.text}")
                
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as e:
                logger.error(f"HTTP error calling Freepik API: {e}")
                if hasattr(e, 'response'):
                    logger.error(f"Response text: {e.response.text if hasattr(e.response, 'text') else 'No response text'}")
                raise
            except Exception as e:
                logger.error(f"Error calling Freepik API: {e}")
                raise
    
    async def _poll_task_status(self, endpoint: str, task_id: str, max_attempts: int = 60) -> Dict[str, Any]:
        """Poll task status until completion. Handles Freepik's { data: { status, generated } } shape."""
        self._ensure_config_loaded()
        if not self.api_token:
            raise ValueError("Freepik API key not configured")
        
        for attempt in range(max_attempts):
            try:
                url = f"{self.api_url}/v1/ai/{endpoint}/{task_id}"
                headers = {'x-freepik-api-key': self.api_token}

                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.get(url, headers=headers)
                    response.raise_for_status()
                    result = response.json()

                container = result.get('data') if isinstance(result, dict) and 'data' in result else result
                status = (container.get('status') or '').lower() if isinstance(container, dict) else ''

                if status in ['completed', 'success', 'succeeded', 'done']:
                    return container if isinstance(container, dict) else result
                if status in ['failed', 'error', 'cancelled']:
                    raise RuntimeError(f"Task failed: {container}")

                await asyncio.sleep(2)

            except Exception as e:
                logger.error(f"Error polling task status: {e}")
                if isinstance(e, RuntimeError) and str(e).startswith("Task failed:"):
                    raise
                if attempt == max_attempts - 1:
                    raise
                await asyncio.sleep(2)

        raise Exception("Task polling timeout")

    @staticmethod
    def _extract_result_url(container: Dict[str, Any]) -> Optional[str]:
        """Try to extract a usable result URL from Freepik final payload."""
        if not isinstance(container, dict):
            return None
        # Common direct keys
        for key in ['result_url', 'url', 'high_resolution', 'preview']:
            if key in container and isinstance(container[key], str):
                return container[key]
        # Generated list
        generated = container.get('generated')
        if isinstance(generated, list) and generated:
            first = generated[0]
            if isinstance(first, str):
                return first
            if isinstance(first, dict):
                for key in ['url', 'high_resolution', 'preview']:
                    if key in first and isinstance(first[key], str):
                        return first[key]
        return None
    
    def _convert_image_to_base64(self, image_data: str) -> str:
        """Convert image data to base64 format"""
        if image_data.startswith('data:'):
            return image_data.split(',', 1)[1]
        elif image_data.startswith('http'):
            return image_data
        else:
            return image_data
    
    async def _upload_base64_to_temp_url(self, base64_data: str) -> str:
        """Upload base64 image data to Supabase Storage and return public URL"""
        try:
            logger.debug("Uploading base64 image to Supabase Storage...")
            
            image_bytes = base64.b64decode(base64_data)
            unique_id = str(uuid.uuid4())
            filename = f"temp_image_{unique_id}.png"
            
            storage_url = await storage_service.upload_file(
                file_path=filename,
                file_data=image_bytes,
                content_type='image/png',
                directory='temp'
            )
            
            if storage_url:
                logger.debug(f"✅ Successfully uploaded to Supabase Storage: {storage_url}")
                return storage_url
            else:
                raise Exception("Failed to upload to Supabase Storage")
            
        except Exception as e:
            logger.error(f"Error uploading to Supabase Storage: {e}")
            raise
    
    async def _convert_local_url_to_public(self, local_url: str) -> str:
        """Convert local URL to public Supabase URL"""
        try:
            logger.debug(f"Converting local URL to public: {local_url}")
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(local_url)
                response.raise_for_status()
                image_bytes = response.content
            
            unique_id = str(uuid.uuid4())
            filename = f"temp_image_{unique_id}.png"
            
            storage_url = await storage_service.upload_file(
                file_path=filename,
                file_data=image_bytes,
                content_type='image/png',
                directory='temp'
            )
            
            if storage_url:
                logger.debug(f"✅ Successfully converted local URL to Supabase: {storage_url}")
                return storage_url
            else:
                raise Exception("Failed to upload to Supabase Storage")
            
        except Exception as e:
            logger.error(f"Error converting local URL to public: {e}")
            raise
    
    async def _download_image_to_base64(self, image_url: str) -> str:
        """Download image from URL and convert to base64"""
        try:
            logger.debug(f"Downloading image from URL: {image_url}")
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(image_url)
                response.raise_for_status()
                image_bytes = response.content
            
            base64_data = base64.b64encode(image_bytes).decode('utf-8')
            logger.debug(f"Successfully downloaded and converted to base64: {len(base64_data)} chars")
            
            return base64_data
            
        except Exception as e:
            logger.error(f"Error downloading image to base64: {e}")
            raise
    
    async def remove_background(self, image_url: str) -> str:
        """
        Remove background from image using Freepik API
        
        Args:
            image_url: URL or base64 data of the image
            
        Returns:
            URL of the processed image
        """
        try:
            logger.info(f"Starting background removal for image: {image_url[:50]}...")
            
            # Always ensure we have a public URL for Freepik API
            if image_url.startswith('data:'):
                base64_data = image_url.split(',', 1)[1]
                image_url = await self._upload_base64_to_temp_url(base64_data)
                logger.debug(f"Converted base64 to temp URL: {image_url[:50]}...")
            elif image_url.startswith('http://localhost') or image_url.startswith('http://127.0.0.1'):
                logger.warning(f"Local URL detected, downloading and re-uploading: {image_url}")
                image_url = await self._convert_local_url_to_public(image_url)
                logger.debug(f"Converted local URL to public URL: {image_url[:50]}...")
            
            data = {'image_url': image_url}
            result = await self._make_form_request('beta/remove-background', data)
            
            # Handle different response formats
            if 'result_url' in result:
                logger.info("Background removal completed successfully")
                return result['result_url']
            elif 'url' in result:
                logger.info("Background removal completed successfully (using 'url' field)")
                return result['url']
            elif 'high_resolution' in result:
                logger.info("Background removal completed successfully (using 'high_resolution' field)")
                return result['high_resolution']
            else:
                logger.error(f"Unexpected response format: {result}")
                raise Exception(f"Unexpected response format: {result}")
                
        except Exception as e:
            logger.error(f"Error removing background: {e}")
            raise
    
    async def upscale_image(self, image_data: str, scale_factor: str = "2x", 
                          optimized_for: str = "standard", creativity: int = 2) -> str:
        """
        Upscale image using Freepik API
        
        Args:
            image_data: Base64 encoded image data or URL
            scale_factor: Scale factor (2x, 4x, etc.)
            optimized_for: Optimization type (standard, faces, etc.)
            creativity: Creativity level (0-10)
            
        Returns:
            URL of the upscaled image
        """
        try:
            logger.info(f"Starting image upscaling with scale factor: {scale_factor}")
            
            # Handle different input types
            if image_data.startswith('data:'):
                base64_data = self._convert_image_to_base64(image_data)
            elif image_data.startswith('http://localhost') or image_data.startswith('http://127.0.0.1'):
                logger.warning(f"Local URL detected for upscaling, downloading: {image_data}")
                base64_data = await self._download_image_to_base64(image_data)
            else:
                base64_data = image_data
            
            data = {
                'image': base64_data,
                'scale_factor': scale_factor,
                'optimized_for': optimized_for,
            }
            
            logger.debug(f"Upscale data keys: {list(data.keys())}")
            logger.debug(f"Base64 data length: {len(base64_data)}")
            logger.debug(f"Scale factor: {scale_factor}")
            
            result = await self._make_request('image-upscaler', data)
            task_container = result.get('data') if isinstance(result, dict) and 'data' in result else result
            task_id = task_container.get('task_id') if isinstance(task_container, dict) else None

            if not task_id:
                raise Exception(f"No task ID returned: {result}")
            
            logger.info(f"Upscaling task started with ID: {task_id}")

            final_container = await self._poll_task_status('image-upscaler', task_id)

            url = self._extract_result_url(final_container)
            if url:
                logger.info("Image upscaling completed successfully")
                return url
            logger.error(f"Unexpected final result format: {final_container}")
            raise Exception(f"Unexpected final result format: {final_container}")
                
        except Exception as e:
            logger.error(f"Error upscaling image: {e}")
            raise
    
    async def expand_image(self, image_data: str, left: int = 1024, right: int = 1024, 
                         top: int = 1024, bottom: int = 1024, prompt: str = "") -> str:
        """
        Expand image boundaries using Freepik API
        
        Args:
            image_data: Base64 encoded image data or URL
            left: Pixels to expand on left side
            right: Pixels to expand on right side
            top: Pixels to expand on top
            bottom: Pixels to expand on bottom
            prompt: Optional prompt for expansion style
            
        Returns:
            URL of the expanded image
        """
        try:
            logger.info(f"Starting image expansion: left={left}, right={right}, top={top}, bottom={bottom}")
            
            # Handle different input types
            if image_data.startswith('data:'):
                base64_data = self._convert_image_to_base64(image_data)
            elif image_data.startswith('http://localhost') or image_data.startswith('http://127.0.0.1'):
                logger.warning(f"Local URL detected for expansion, downloading: {image_data}")
                base64_data = await self._download_image_to_base64(image_data)
            else:
                base64_data = image_data
            
            data = {
                'image': base64_data,
                'prompt': prompt,
                'left': left,
                'right': right,
                'top': top,
                'bottom': bottom
            }
            
            result = await self._make_request('image-expand/flux-pro', data)
            task_container = result.get('data') if isinstance(result, dict) and 'data' in result else result
            task_id = task_container.get('task_id') if isinstance(task_container, dict) else None
            
            if not task_id:
                raise Exception(f"No task ID returned: {result}")
            
            logger.info(f"Image expansion task started with ID: {task_id}")

            final_container = await self._poll_task_status('image-expand/flux-pro', task_id)

            url = self._extract_result_url(final_container)
            if url:
                logger.info("Image expansion completed successfully")
                return url
            logger.error(f"Unexpected final result format: {final_container}")
            raise Exception(f"Unexpected final result format: {final_container}")
                
        except Exception as e:
            logger.error(f"Error expanding image: {e}")
            raise


# Global instance
freepik_unified_service = FreepikUnifiedService()

