"""
Freepik Video Provider
Implements video generation using Freepik's APIs:
- Kling v2.5 Pro (image-to-video)
- Minimax Hailuo 02 768p/1080p (text/image-to-video)
"""

import os
import asyncio
import aiohttp
from typing import Optional, Any, Dict
from .video_base_provider import VideoProviderBase
from services.freepik_video_service import FreepikVideoService
from services.freepik_wan_service import FreepikWanService
from services.config_service import FILES_DIR
from tools.utils.image_utils import generate_image_id


class FreepikVideoProvider(VideoProviderBase, provider_name="freepik"):
    """
    Freepik video generation provider
    
    Supported Models:
    - freepik-kling-v2-5-pro: Image-to-video with motion control (5s)
    - freepik-minimax-hailuo-02-768p: Text/image-to-video with keyframes (6s, 768p)
    - freepik-minimax-hailuo-02-1080p: Text/image-to-video with keyframes (6s, 1080p)
    - freepik-wan-v2-2-720p: Image-to-video with camera control (5-10s, 720p)
    - freepik-wan-v2-2-580p: Image-to-video with camera control (5-10s, 580p)
    - freepik-wan-v2-2-480p: Image-to-video with camera control (5-10s, 480p)
    """

    def __init__(self):
        """Initialize Freepik video provider"""
        self.service = FreepikVideoService()
        self.wan_service = FreepikWanService()
        
        if not self.service.is_configured():
            print("⚠️  Freepik video provider initialized but API key not configured")
            print("   Add FREEPIK_API_KEY to your .env file")
        else:
            print("✅ Freepik video provider initialized")

    async def generate(
        self,
        prompt: str,
        model: str,
        resolution: str = "480p",
        duration: int = 5,
        aspect_ratio: str = "16:9",
        input_images: Optional[list[str]] = None,
        camera_fixed: bool = True,
        **kwargs: Any,
    ) -> str:
        """
        Generate video using Freepik APIs
        
        Args:
            prompt: Video generation prompt
            model: Model name (kling-v2-5-pro, minimax-hailuo-02-768p, minimax-hailuo-02-1080p)
            resolution: Video resolution (mapped to 768p/1080p for Minimax)
            duration: Video duration in seconds
            aspect_ratio: Video aspect ratio (not used by Freepik, kept for compatibility)
            input_images: Optional input images for reference
            camera_fixed: Whether to keep camera fixed (passed in prompt for Kling)
            **kwargs: Additional parameters (negative_prompt, cfg_scale, prompt_optimizer, etc.)
            
        Returns:
            str: Local path to generated video file
            
        Raises:
            ValueError: If API not configured or invalid model
            Exception: If video generation fails
        """
        if not self.service.is_configured():
            raise ValueError(
                "Freepik API key is not configured. "
                "Please add FREEPIK_API_KEY to your .env file"
            )

        print(f"\n🎬 Freepik Video Generation")
        print(f"   Model: {model}")
        print(f"   Prompt: {prompt[:100]}...")
        print(f"   Duration: {duration}s")
        print(f"   Input images: {len(input_images) if input_images else 0}")

        # Extract session_id and tool_call_id for progress updates
        # Remove them from kwargs to avoid duplicate arguments
        session_id = kwargs.pop('session_id', None)
        tool_call_id = kwargs.pop('tool_call_id', None)

        # Route to appropriate model
        if "wan" in model.lower():
            return await self._generate_with_wan(
                prompt=prompt,
                model=model,
                input_images=input_images,
                duration=duration,
                aspect_ratio=aspect_ratio,
                resolution=resolution,
                session_id=session_id,
                tool_call_id=tool_call_id,
                **kwargs
            )
        elif "kling" in model.lower():
            return await self._generate_with_kling(
                prompt=prompt,
                input_images=input_images,
                duration=duration,
                camera_fixed=camera_fixed,
                session_id=session_id,
                tool_call_id=tool_call_id,
                **kwargs
            )
        elif "minimax" in model.lower() or "hailuo" in model.lower():
            # Determine resolution from model name or resolution param
            if "1080p" in model.lower():
                target_resolution = "1080p"
            elif "768p" in model.lower():
                target_resolution = "768p"
            else:
                # Map standard resolution to Freepik resolutions
                target_resolution = self._map_resolution(resolution)
            
            return await self._generate_with_minimax(
                prompt=prompt,
                resolution=target_resolution,
                input_images=input_images,
                duration=duration,
                session_id=session_id,
                tool_call_id=tool_call_id,
                **kwargs
            )
        else:
            raise ValueError(
                f"Unknown Freepik video model: {model}. "
                "Supported: kling-v2-5-pro, minimax-hailuo-02-768p, minimax-hailuo-02-1080p"
            )

    def _map_resolution(self, resolution: str) -> str:
        """
        Map standard resolution strings to Freepik resolutions
        
        Args:
            resolution: Standard resolution (480p, 720p, 1080p, etc.)
            
        Returns:
            Freepik resolution ("768p" or "1080p")
        """
        # Map to Freepik's supported resolutions
        resolution_map = {
            "480p": "768p",
            "720p": "768p",
            "768p": "768p",
            "1080p": "1080p",
            "1440p": "1080p",
            "4k": "1080p",
            "2160p": "1080p",
        }
        
        mapped = resolution_map.get(resolution.lower(), "768p")
        print(f"   📐 Resolution mapping: {resolution} → {mapped}")
        return mapped

    async def _generate_with_kling(
        self,
        prompt: str,
        input_images: Optional[list[str]],
        duration: int,
        camera_fixed: bool,
        session_id: Optional[str] = None,
        tool_call_id: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        """
        Generate video using Kling v2.5 Pro (image-to-video)
        
        Kling requires an input image and generates motion based on prompt.
        """
        print(f"\n🎨 Using Kling v2.5 Pro")
        
        # Kling REQUIRES an input image
        if not input_images or len(input_images) == 0:
            raise ValueError(
                "Kling v2.5 Pro requires at least one input image. "
                "Use Minimax Hailuo for text-to-video without images."
            )

        # Use first image as input
        image_path = input_images[0]
        print(f"   📷 Input image: {image_path}")

        # Enhance prompt with camera instructions if needed
        enhanced_prompt = prompt
        if camera_fixed:
            enhanced_prompt = f"{prompt} (camera fixed, no movement)"
        
        # Get optional parameters
        negative_prompt = kwargs.get('negative_prompt')
        cfg_scale = kwargs.get('cfg_scale', 0.5)

        print(f"   💬 Enhanced prompt: {enhanced_prompt}")
        print(f"   🎚️  CFG scale: {cfg_scale}")

        # Generate video
        try:
            result = await self.service.generate_video_kling(
                image=image_path,
                prompt=enhanced_prompt,
                negative_prompt=negative_prompt,
                duration=duration,
                cfg_scale=cfg_scale,
                timeout=600,
                session_id=session_id,
                tool_call_id=tool_call_id,
            )

            # Extract video URL from result
            data = result.get('data', {})
            generated = data.get('generated', [])
            
            if not generated or len(generated) == 0:
                raise Exception("No video URLs in Kling response")

            video_url = generated[0]
            print(f"   ✅ Video generated: {video_url}")

            # Download and save video
            local_path = await self._download_and_save_video(video_url)
            print(f"   💾 Saved to: {local_path}")

            return local_path

        except Exception as e:
            print(f"   ❌ Kling generation failed: {e}")
            raise

    async def _generate_with_minimax(
        self,
        prompt: str,
        resolution: str,
        input_images: Optional[list[str]],
        duration: int,
        session_id: Optional[str] = None,
        tool_call_id: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        """
        Generate video using Minimax Hailuo 02 (text/image-to-video)
        
        Minimax supports:
        - Text-to-video (no input images)
        - Image-to-video with keyframes (1-2 input images)
        """
        print(f"\n🎨 Using Minimax Hailuo 02 {resolution}")

        # Determine keyframes
        first_frame = None
        last_frame = None
        
        if input_images and len(input_images) > 0:
            first_frame = input_images[0]
            print(f"   📷 First frame: {first_frame}")
            
            if len(input_images) > 1:
                last_frame = input_images[1]
                print(f"   📷 Last frame: {last_frame}")
        else:
            print(f"   📝 Text-to-video mode (no input images)")

        # Get optional parameters
        prompt_optimizer = kwargs.get('prompt_optimizer', True)

        print(f"   💬 Prompt: {prompt}")
        print(f"   🔧 Prompt optimizer: {prompt_optimizer}")

        # Generate video
        try:
            result = await self.service.generate_video_minimax(
                prompt=prompt,
                resolution=resolution,
                first_frame_image=first_frame,
                last_frame_image=last_frame,
                duration=duration,
                prompt_optimizer=prompt_optimizer,
                timeout=600,
                session_id=session_id,
                tool_call_id=tool_call_id,
            )

            # Extract video URL from result
            data = result.get('data', {})
            generated = data.get('generated', [])
            
            if not generated or len(generated) == 0:
                raise Exception("No video URLs in Minimax response")

            video_url = generated[0]
            print(f"   ✅ Video generated: {video_url}")

            # Download and save video
            local_path = await self._download_and_save_video(video_url)
            print(f"   💾 Saved to: {local_path}")

            return local_path

        except Exception as e:
            print(f"   ❌ Minimax generation failed: {e}")
            raise

    async def _download_and_save_video(self, video_url: str) -> str:
        """
        Download video from URL and save to local storage
        
        Args:
            video_url: URL of generated video
            
        Returns:
            str: Local file path
        """
        print(f"   ⬇️  Downloading video from: {video_url}")

        # Generate unique filename
        video_id = generate_image_id()
        filename = f"freepik_video_{video_id}.mp4"
        
        # Determine save directory
        video_dir = os.path.join(FILES_DIR, "videos")
        os.makedirs(video_dir, exist_ok=True)
        
        local_path = os.path.join(video_dir, filename)

        # Download video with SSL context
        import ssl
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        connector = aiohttp.TCPConnector(ssl=ssl_context)
        async with aiohttp.ClientSession(connector=connector) as session:
            async with session.get(video_url, timeout=aiohttp.ClientTimeout(total=300)) as response:
                if response.status == 200:
                    with open(local_path, 'wb') as f:
                        while True:
                            chunk = await response.content.read(8192)
                            if not chunk:
                                break
                            f.write(chunk)
                    
                    file_size = os.path.getsize(local_path)
                    print(f"   ✅ Downloaded {file_size / 1024 / 1024:.2f} MB")
                    return local_path
                else:
                    error_text = await response.text()
                    raise Exception(
                        f"Failed to download video: HTTP {response.status} - {error_text}"
                    )

    async def _generate_with_wan(
        self,
        prompt: str,
        model: str,
        input_images: Optional[list[str]],
        duration: int,
        aspect_ratio: str,
        resolution: str,
        session_id: Optional[str],
        tool_call_id: Optional[str],
        **kwargs: Any,
    ) -> str:
        """
        Generate video using Wan v2.2 (image-to-video with camera control)
        
        Wan v2.2 supports:
        - Image-to-video with motion/camera control prompts
        - Multiple resolutions: 720p, 580p, 480p
        - Configurable duration: 5s or 10s
        - Multiple aspect ratios: auto, 16:9, 9:16, 1:1
        """
        # Extract resolution from model name
        if "720p" in model.lower():
            wan_resolution = "720p"
        elif "580p" in model.lower():
            wan_resolution = "580p"
        elif "480p" in model.lower():
            wan_resolution = "480p"
        else:
            wan_resolution = resolution  # Fallback to resolution param
        
        print(f"\n🎨 Using Wan v2.2 {wan_resolution}")

        # Wan requires at least one input image
        if not input_images or len(input_images) == 0:
            raise ValueError("Wan v2.2 requires at least one input image for video generation")
        
        input_image = input_images[0]
        print(f"   📷 Input image: {input_image}")

        # Get optional seed parameter
        seed = kwargs.get('seed', None)

        print(f"   💬 Prompt: {prompt}")
        print(f"   ⏱️  Duration: {duration}s")
        print(f"   📐 Aspect ratio: {aspect_ratio}")
        if seed:
            print(f"   🌱 Seed: {seed}")

        # Generate video
        try:
            result = await self.wan_service.generate_video(
                image=input_image,
                prompt=prompt,
                duration=str(duration),
                aspect_ratio=aspect_ratio,
                resolution=wan_resolution,
                seed=seed,
            )

            video_url = result.get('result_url')
            if not video_url:
                raise Exception("No video URL in Wan v2.2 response")
            
            print(f"   ✅ Video generated: {video_url}")

            # Download and save video
            local_path = await self._download_and_save_video(video_url)
            print(f"   💾 Saved to: {local_path}")

            return local_path

        except Exception as e:
            print(f"   ❌ Wan v2.2 generation failed: {e}")
            raise

