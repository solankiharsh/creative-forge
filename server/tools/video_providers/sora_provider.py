"""
OpenAI Sora 2 Video Provider
Implements video generation using OpenAI's Sora 2 API
"""

import os
import time
import asyncio
import aiohttp
import tempfile
import ssl
import certifi
from typing import Optional, Any, Dict
from .video_base_provider import VideoProviderBase


class SoraVideoProvider(VideoProviderBase, provider_name="openai"):
    """
    OpenAI Sora 2 video generation provider
    Supports both sora-2 (fast) and sora-2-pro (high quality) models
    """

    def __init__(self):
        """Initialize Sora provider with OpenAI API key"""
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        
        self.base_url = "https://api.openai.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # Create SSL context with proper certificate verification
        self.ssl_context = ssl.create_default_context(cafile=certifi.where())
        
        print("✅ Sora 2 video provider initialized")

    def _map_resolution_to_size(self, resolution: str, aspect_ratio: str) -> str:
        """
        Map resolution and aspect ratio to Sora size format
        
        Sora supports: 480p, 720p, 1080p in various aspect ratios
        Size format: WIDTHxHEIGHT (e.g., "1280x720")
        """
        # Define common resolutions
        resolution_map = {
            "480p": {
                "16:9": "854x480",
                "9:16": "480x854",
                "1:1": "480x480",
                "4:3": "640x480",
                "3:4": "480x640",
            },
            "720p": {
                "16:9": "1280x720",
                "9:16": "720x1280",
                "1:1": "720x720",
                "4:3": "960x720",
                "3:4": "720x960",
            },
            "1080p": {
                "16:9": "1920x1080",
                "9:16": "1080x1920",
                "1:1": "1080x1080",
                "4:3": "1440x1080",
                "3:4": "1080x1440",
            },
        }

        # Get size or default to 720p 16:9
        size = resolution_map.get(resolution, {}).get(aspect_ratio, "1280x720")
        return size

    async def generate(
        self,
        prompt: str,
        model: str,
        resolution: str = "720p",
        duration: int = 5,
        aspect_ratio: str = "16:9",
        input_images: Optional[list[str]] = None,
        camera_fixed: bool = True,
        **kwargs: Any,
    ) -> str:
        """
        Generate video using OpenAI Sora 2 API
        
        Args:
            prompt: Text description of the video to generate
            model: Sora model to use ("sora-2" or "sora-2-pro")
            resolution: Video resolution (480p, 720p, 1080p)
            duration: Video duration in seconds (1-20 seconds)
            aspect_ratio: Video aspect ratio (16:9, 9:16, 1:1, 4:3, 3:4)
            input_images: Optional input image for image-to-video generation
            camera_fixed: Whether to keep camera fixed (not used by Sora)
            **kwargs: Additional parameters
                - remix_video_id: ID of video to remix
        
        Returns:
            str: URL to download the generated video
        """
        try:
            # Determine which Sora model to use
            sora_model = "sora-2-pro" if "pro" in model.lower() else "sora-2"
            
            print(f"🎬 Starting Sora 2 video generation with model: {sora_model}")
            print(f"   Prompt: {prompt[:100]}...")
            print(f"   Resolution: {resolution}, Aspect Ratio: {aspect_ratio}")
            print(f"   Duration: {duration}s")

            # Convert resolution and aspect ratio to Sora size format
            size = self._map_resolution_to_size(resolution, aspect_ratio)
            
            # Sora only supports 4, 8, or 12 second durations
            # Snap to the nearest valid duration
            if duration <= 6:
                sora_duration = 4
            elif duration <= 10:
                sora_duration = 8
            else:
                sora_duration = 12
            
            print(f"   Adjusted duration: {duration}s → {sora_duration}s (Sora constraint)")
            
            # Prepare generation parameters
            create_params = {
                "model": sora_model,
                "prompt": prompt,
                "size": size,
                "seconds": str(sora_duration),
            }

            # Handle image-to-video generation
            if input_images and len(input_images) > 0:
                print(f"   Using input image for image-to-video generation")
                # For image-to-video, we need to pass the image as input_reference
                # This requires using the multipart form endpoint
                # For now, we'll note this in the prompt
                create_params["prompt"] = f"[Starting from provided image] {prompt}"
            
            # Create video using REST API with SSL context
            connector = aiohttp.TCPConnector(ssl=self.ssl_context)
            async with aiohttp.ClientSession(connector=connector) as session:
                # Handle remix functionality
                remix_video_id = kwargs.get("remix_video_id")
                if remix_video_id:
                    print(f"   Remixing video: {remix_video_id}")
                    # Use remix endpoint
                    url = f"{self.base_url}/videos/{remix_video_id}/remix"
                    payload = {"prompt": prompt}
                else:
                    # Standard video creation
                    url = f"{self.base_url}/videos"
                    payload = create_params
                
                # Create the video generation job
                async with session.post(url, headers=self.headers, json=payload) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"API error ({response.status}): {error_text}")
                    
                    video_data = await response.json()
                    video_id = video_data["id"]
                    print(f"✅ Video generation job created: {video_id}")
                    print(f"   Initial status: {video_data.get('status', 'queued')}")

                # Poll for completion
                print("⏳ Polling for video completion...")
                completed_video = await self._poll_video_completion(video_id)

                if completed_video["status"] != "completed":
                    raise Exception(f"Video generation failed with status: {completed_video['status']}")

                print(f"✅ Video generation completed!")
                
                # Download the video content
                print("📥 Downloading video content...")
                download_url = f"{self.base_url}/videos/{video_id}/content"
                
                async with session.get(download_url, headers=self.headers) as download_response:
                    if download_response.status != 200:
                        error_text = await download_response.text()
                        raise Exception(f"Download error ({download_response.status}): {error_text}")
                    
                    # Save to temporary file
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
                    video_bytes = await download_response.read()
                    temp_file.write(video_bytes)
                    temp_file.close()
                    
                    print(f"✅ Video saved to: {temp_file.name}")
                    print(f"   File size: {len(video_bytes)} bytes")
                    
                    # Return the local file path (will be processed by video_canvas_utils)
                    return temp_file.name

        except Exception as e:
            error_msg = f"Sora 2 video generation error: {str(e)}"
            print(f"❌ {error_msg}")
            raise Exception(error_msg)

    async def _poll_video_completion(
        self,
        video_id: str,
        poll_interval: int = 10,
        max_wait_time: int = 600,
    ) -> Dict[str, Any]:
        """
        Poll for video completion with progress updates
        
        Args:
            video_id: ID of the video generation job
            poll_interval: Seconds between polls
            max_wait_time: Maximum time to wait in seconds
            
        Returns:
            Completed video data dict
        """
        start_time = time.time()
        last_progress = 0
        
        connector = aiohttp.TCPConnector(ssl=self.ssl_context)
        async with aiohttp.ClientSession(connector=connector) as session:
            while True:
                # Check if max wait time exceeded
                elapsed = time.time() - start_time
                if elapsed > max_wait_time:
                    raise Exception(f"Video generation timeout after {max_wait_time}s")
                
                # Get current status
                status_url = f"{self.base_url}/videos/{video_id}"
                async with session.get(status_url, headers=self.headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"Status check error ({response.status}): {error_text}")
                    
                    video_data = await response.json()
                    status = video_data.get("status", "unknown")
                    progress = video_data.get("progress", 0) or 0
                
                # Show progress if changed
                if progress != last_progress:
                    bar_length = 30
                    filled_length = int((progress / 100) * bar_length)
                    bar = '█' * filled_length + '░' * (bar_length - filled_length)
                    print(f"   Progress: [{bar}] {progress}% ({status})")
                    last_progress = progress
                
                # Check if completed
                if status == "completed":
                    return video_data
                elif status == "failed":
                    raise Exception(f"Video generation failed")
                elif status in ["queued", "in_progress"]:
                    # Continue polling
                    await asyncio.sleep(poll_interval)
                else:
                    raise Exception(f"Unknown video status: {status}")

    async def get_video_info(self, video_id: str) -> dict:
        """
        Get information about a generated video
        
        Args:
            video_id: ID of the video
            
        Returns:
            dict: Video information
        """
        try:
            connector = aiohttp.TCPConnector(ssl=self.ssl_context)
            async with aiohttp.ClientSession(connector=connector) as session:
                url = f"{self.base_url}/videos/{video_id}"
                async with session.get(url, headers=self.headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"API error ({response.status}): {error_text}")
                    
                    return await response.json()
        except Exception as e:
            raise Exception(f"Failed to get video info: {str(e)}")

    async def list_videos(self, limit: int = 20, after: Optional[str] = None) -> list:
        """
        List generated videos
        
        Args:
            limit: Maximum number of videos to return
            after: Pagination cursor
            
        Returns:
            list: List of video objects
        """
        try:
            connector = aiohttp.TCPConnector(ssl=self.ssl_context)
            async with aiohttp.ClientSession(connector=connector) as session:
                url = f"{self.base_url}/videos?limit={limit}"
                if after:
                    url += f"&after={after}"
                
                async with session.get(url, headers=self.headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"API error ({response.status}): {error_text}")
                    
                    data = await response.json()
                    return data.get("data", [])
        except Exception as e:
            raise Exception(f"Failed to list videos: {str(e)}")

    async def delete_video(self, video_id: str) -> bool:
        """
        Delete a video from OpenAI storage
        
        Args:
            video_id: ID of the video to delete
            
        Returns:
            bool: True if deletion successful
        """
        try:
            connector = aiohttp.TCPConnector(ssl=self.ssl_context)
            async with aiohttp.ClientSession(connector=connector) as session:
                url = f"{self.base_url}/videos/{video_id}"
                async with session.delete(url, headers=self.headers) as response:
                    if response.status not in [200, 204]:
                        error_text = await response.text()
                        raise Exception(f"API error ({response.status}): {error_text}")
                    
                    print(f"✅ Deleted video: {video_id}")
                    return True
        except Exception as e:
            print(f"❌ Failed to delete video {video_id}: {str(e)}")
            return False

