"""
Replicate Video Provider
Handles video generation using Replicate API directly
"""

import os
import asyncio
import aiohttp
import ssl
from typing import Optional, Any, Dict
from .video_base_provider import VideoProviderBase
from services.config_service import FILES_DIR, config_service
from tools.utils.image_utils import process_input_image, generate_image_id
from utils.logger_config import logger


class ReplicateVideoProvider(VideoProviderBase, provider_name="replicate"):
    """Replicate video generation provider - direct API access"""

    def __init__(self):
        super().__init__()
        self.client = None  # Lazy initialization

    def _get_client(self):
        """Get Replicate client with lazy initialization"""
        if self.client is None:
            import replicate
            
            # Get API key from config service or environment
            api_key = None
            try:
                config = config_service.app_config.get('replicate', {})
                api_key = str(config.get("api_key", "")).strip()
            except Exception as e:
                logger.debug(f"Could not get API key from config service: {e}")
                pass
            
            # Try REPLICATE_API_KEY first (correct name)
            if not api_key:
                api_key = os.getenv('REPLICATE_API_KEY', '').strip()
            
            # Fallback to RECRAFT_API_KEY for backward compatibility
            if not api_key:
                api_key = os.getenv('RECRAFT_API_KEY', '').strip()
                if api_key:
                    logger.warning("⚠️ Using RECRAFT_API_KEY environment variable. Please use REPLICATE_API_KEY instead.")
            
            # Validate API key format
            if not api_key:
                raise ValueError(
                    "Replicate API key is not configured. "
                    "Please set REPLICATE_API_KEY environment variable "
                    "or configure it in settings."
                )
            
            # Check if key looks valid (Replicate keys start with r8_)
            if not api_key.startswith('r8_'):
                logger.warning(f"⚠️ Replicate API key doesn't start with 'r8_' - key format may be incorrect.")
            
            try:
                self.client = replicate.Client(api_token=api_key)
                logger.info("✅ Replicate video client initialized successfully")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Replicate client: {e}")
                raise ValueError(f"Failed to initialize Replicate client: {e}")
            
        return self.client

    def _map_resolution_for_model(self, resolution: str, model: str) -> str:
        """
        Map our resolution format to model-specific format
        
        Args:
            resolution: Our resolution format (e.g., "480p", "720p", "1080p")
            model: Model identifier to determine format
            
        Returns:
            str: Model-specific resolution value
        """
        # Normalize input
        normalized = resolution.lower().replace("p", "").strip()
        
        # Veo models use "720p" or "1080p" format
        if "veo" in model.lower():
            if normalized in ["480", "720"]:
                return "720p"
            elif normalized in ["1080"]:
                return "1080p"
            else:
                return "720p"  # Default
        
        # Default mapping
        resolution_map = {
            "480": "480p",
            "720": "720p",
            "1080": "1080p",
        }
        return resolution_map.get(normalized, "720p")

    async def generate(
        self,
        prompt: str,
        model: str,
        resolution: str = "720p",
        duration: int = 5,
        aspect_ratio: str = "16:9",
        input_images: Optional[list[str]] = None,
        camera_fixed: bool = True,
        session_id: Optional[str] = None,
        tool_call_id: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        """
        Generate video using Replicate API
        
        Args:
            prompt: Video generation prompt
            model: Replicate model identifier (e.g., "google/veo-3-fast")
            resolution: Video resolution (480p, 720p, 1080p)
            duration: Video duration in seconds (not all models support this)
            aspect_ratio: Video aspect ratio (16:9, 4:3, etc.)
            input_images: Optional input images for reference
            camera_fixed: Whether to keep camera fixed (not used by all models)
            session_id: Session ID for progress updates
            tool_call_id: Tool call ID for progress updates
            **kwargs: Additional provider-specific parameters
            
        Returns:
            str: Video URL for download
        """
        try:
            client = self._get_client()
            
            logger.info(f"🎬 Generating video with Replicate model: {model}")
            logger.debug(f"   Prompt: {prompt[:100]}...")
            logger.debug(f"   Resolution: {resolution}")
            
            # Prepare input parameters based on model
            input_params = {}
            
            # Some models don't use prompt (e.g., omni-human without 1.5)
            if "omni-human" in model.lower() and "1.5" not in model.lower():
                # Original omni-human doesn't use prompt, only audio and image
                pass
            else:
                input_params["prompt"] = prompt
            
            # Map resolution for the specific model
            mapped_resolution = self._map_resolution_for_model(resolution, model)
            input_params["resolution"] = mapped_resolution
            
            # Handle model-specific parameters
            # Handle Minimax models
            if "minimax" in model.lower():
                # Minimax/video-01 supports prompt and prompt_optimizer
                input_params["prompt"] = prompt
                
                # Add prompt_optimizer if provided in kwargs
                if "prompt_optimizer" in kwargs:
                    input_params["prompt_optimizer"] = kwargs.get("prompt_optimizer")
                    logger.debug(f"   Using prompt_optimizer: {kwargs.get('prompt_optimizer')}")
                
                # Minimax doesn't use resolution parameter in the same way
                # Remove it to avoid conflicts
                input_params.pop("resolution", None)
                    
            elif "veo-3.1" in model.lower() and "fast" not in model.lower():
                # Veo 3.1 supports reference_images (array)
                if input_images and len(input_images) > 0:
                    processed_images = []
                    for img_url in input_images:
                        processed_img = await process_input_image(img_url)
                        processed_images.append(processed_img)
                    input_params["reference_images"] = processed_images
                    logger.debug(f"   Using reference_images array with {len(processed_images)} images")
                    
            elif "veo-3.1-fast" in model.lower():
                # Veo 3.1 Fast supports image, prompt, last_frame
                # Replicate expects URL strings, so use original URLs directly if they're HTTP/HTTPS
                if input_images and len(input_images) > 0:
                    img_url = input_images[0]
                    if img_url.startswith('http://') or img_url.startswith('https://'):
                        # Use URL directly for Replicate
                        input_params["image"] = img_url
                        logger.debug(f"   Using image URL directly: {img_url[:100]}...")
                    else:
                        # Process non-URL inputs (file paths, etc.)
                        processed_img = await process_input_image(img_url)
                        if processed_img and not processed_img.startswith('data:'):
                            input_params["image"] = processed_img
                        elif processed_img and processed_img.startswith('data:'):
                            # Data URLs not supported by Replicate, skip
                            logger.warning(f"⚠️ Cannot use data URL for Replicate image input, skipping")
                
                if kwargs.get("last_frame"):
                    last_frame_url = kwargs.get("last_frame")
                    if last_frame_url.startswith('http://') or last_frame_url.startswith('https://'):
                        # Use URL directly for Replicate
                        input_params["last_frame"] = last_frame_url
                        logger.debug(f"   Using last_frame URL directly: {last_frame_url[:100]}...")
                    else:
                        # Process non-URL inputs
                        processed_last_frame = await process_input_image(last_frame_url)
                        if processed_last_frame and not processed_last_frame.startswith('data:'):
                            input_params["last_frame"] = processed_last_frame
                        elif processed_last_frame and processed_last_frame.startswith('data:'):
                            logger.warning(f"⚠️ Cannot use data URL for last_frame, skipping")
                    
            elif "veo-3-fast" in model.lower():
                # Veo 3 Fast supports image input
                # Replicate expects URL strings, so use original URLs directly if they're HTTP/HTTPS
                if input_images and len(input_images) > 0:
                    img_url = input_images[0]
                    if img_url.startswith('http://') or img_url.startswith('https://'):
                        # Use URL directly for Replicate
                        input_params["image"] = img_url
                        logger.debug(f"   Using image URL directly: {img_url[:100]}...")
                    else:
                        # Process non-URL inputs (file paths, etc.)
                        processed_img = await process_input_image(img_url)
                        if processed_img and not processed_img.startswith('data:'):
                            input_params["image"] = processed_img
                        elif processed_img and processed_img.startswith('data:'):
                            logger.warning(f"⚠️ Cannot use data URL for Replicate image input, skipping")
            
            # Handle Bytedance Omni Human models
            if "omni-human" in model.lower():
                # Omni Human models support audio and image inputs
                if kwargs.get("audio"):
                    processed_audio = await process_input_image(kwargs.get("audio"))  # Reuse image processor for URLs
                    input_params["audio"] = processed_audio
                    logger.debug(f"   Using audio input: {processed_audio[:100]}...")
                
                # Handle image input for both omni-human and omni-human-1.5
                if input_images and len(input_images) > 0:
                    processed_img = await process_input_image(input_images[0])
                    input_params["image"] = processed_img
                    logger.debug(f"   Using image input: {processed_img[:100]}...")
                
                # fast_mode for omni-human-1.5
                if "omni-human-1.5" in model.lower() and kwargs.get("fast_mode") is not None:
                    input_params["fast_mode"] = kwargs.get("fast_mode")
                    logger.debug(f"   Using fast_mode: {kwargs.get('fast_mode')}")
                
                # Original omni-human doesn't use resolution parameter
                if "1.5" not in model.lower():
                    input_params.pop("resolution", None)
            
            # Handle aspect ratio if model supports it
            if "aspect_ratio" in kwargs:
                input_params["aspect_ratio"] = kwargs.get("aspect_ratio")
            
            # Run the model
            logger.debug(f"🔄 Running Replicate model: {model}")
            logger.debug(f"   Input params: {input_params}")
            
            result = await asyncio.to_thread(client.run, model, input=input_params)
            logger.info(f"📥 Raw result type: {type(result)}")
            
            # Extract video URL from result
            video_url = None
            
            # Handle different result formats
            if isinstance(result, dict):
                video_url = result.get('output')
            elif hasattr(result, 'output'):
                video_url = result.output
            elif hasattr(result, 'url') and callable(getattr(result, 'url', None)):
                video_url = result.url()
            elif isinstance(result, str) and result.startswith('http'):
                video_url = result
            else:
                # Try string conversion
                try:
                    url_str = str(result).strip()
                    if url_str.startswith('http'):
                        video_url = url_str
                except:
                    pass
            
            if not video_url:
                logger.error(f"   ❌ Could not extract video URL from output: {result}")
                raise Exception(f"No video URL returned from Replicate. Output type: {type(result)}")
            
            logger.info(f"✅ Replicate video generation completed: {video_url[:100]}...")
            
            # For Replicate CDN URLs, download and save to Supabase for persistence
            # This avoids CDN expiry issues and ensures videos remain accessible
            if 'replicate.delivery' in video_url or 'replicate.com' in video_url or 'pbxt.replicate.delivery' in video_url:
                logger.info(f"🌐 Downloading Replicate CDN video for Supabase upload: {video_url[:100]}...")
                
                # Download and save video, upload to Supabase
                # Returns Supabase URL if successful, or fallback path if upload fails
                video_result = await self._download_and_save_video(video_url)
                return video_result
            else:
                # For non-CDN URLs, return as-is and let the system handle it
                return video_url
            
        except Exception as e:
            logger.error(f"❌ Error generating video with Replicate: {e}")
            logger.exception("Full exception details:")
            raise Exception(f"Replicate video generation failed: {str(e)}")

    async def _download_and_save_video(self, video_url: str) -> str:
        """
        Download video from Replicate CDN URL and save to local storage and Supabase
        
        Args:
            video_url: URL of the video to download
            
        Returns:
            str: Supabase URL if upload successful, or fallback path (/api/file/{filename}) if upload fails,
                 or original CDN URL as last resort fallback
        """
        try:
            # Create SSL context that doesn't verify certificates (for CDN SSL issues)
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            # Create connector with custom SSL context
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.get(video_url, timeout=aiohttp.ClientTimeout(total=300.0)) as response:
                    if response.status == 200:
                        # Download the full video
                        video_data = await response.read()
                        
                        # Determine mime type and extension from URL
                        if video_url.endswith('.mp4'):
                            mime_type = 'video/mp4'
                            extension = 'mp4'
                        elif video_url.endswith('.webm'):
                            mime_type = 'video/webm'
                            extension = 'webm'
                        else:
                            # Default to mp4
                            mime_type = 'video/mp4'
                            extension = 'mp4'
                        
                        # Generate a filename
                        video_id = generate_image_id()  # Reuse image ID generator
                        filename = f'{video_id}.{extension}'
                        
                        # Save video to local file
                        file_path = os.path.join(FILES_DIR, filename)
                        with open(file_path, 'wb') as f:
                            f.write(video_data)
                        
                        logger.info(f"💾 Saved Replicate video locally: {file_path}")
                        
                        # Return absolute file path - canvas saving service will handle it
                        # The VideoProcessor can handle local file paths
                        return file_path
                    else:
                        raise Exception(f"Failed to download video: HTTP {response.status}")
                        
        except Exception as e:
            logger.error(f"❌ Failed to download video from Replicate CDN: {e}")
            logger.exception("Full exception details:")
            # Try to return the original URL as fallback
            logger.warning(f"⚠️ Returning original CDN URL as fallback (may expire): {video_url[:100]}...")
            return video_url


