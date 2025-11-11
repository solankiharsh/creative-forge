"""
Freepik Kling v2.5 Pro Video Generation Tool
Generate videos from images with motion/camera control
"""

from typing import Annotated, List, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig
from tools.video_generation.video_generation_core import generate_video_with_provider


class GenerateVideoByFreepikKlingInputSchema(BaseModel):
    """Input schema for Freepik Kling v2.5 Pro video generation"""
    
    prompt: str = Field(
        description="Required. Motion/camera movement prompt describing how the image should animate. "
        "Example: 'Slowly zoom in on the subject while maintaining focus' or 'Pan left across the scene'"
    )
    
    input_images: List[str] = Field(
        description="Required. Input image(s) for video generation. Kling v2.5 Pro requires at least one image. "
        "Provide image path or URL."
    )
    
    duration: int = Field(
        default=5,
        description="Video duration in seconds. Kling v2.5 Pro generates 5-second videos. Default: 5"
    )
    
    negative_prompt: Optional[str] = Field(
        default=None,
        description="Optional. What to avoid in the video (e.g., 'distortion, blur, artifacts')"
    )
    
    cfg_scale: float = Field(
        default=0.5,
        description="CFG scale for prompt adherence (0.0-1.0). Higher = more prompt-following. Default: 0.5"
    )
    
    camera_fixed: bool = Field(
        default=True,
        description="Whether to keep camera fixed (True) or allow camera movement (False). Default: True"
    )
    
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_freepik_kling_v2_5_pro",
    description=(
        "Generate high-quality videos from images using Freepik Kling v2.5 Pro. "
        "This tool animates a static image with motion and camera control based on your prompt. "
        "Perfect for: product demos, character animation, scene transitions, cinematic shots. "
        "Generates 5-second videos in high quality. REQUIRES an input image."
    ),
    args_schema=GenerateVideoByFreepikKlingInputSchema,
)
async def generate_video_by_freepik_kling_v2_5_pro(
    prompt: str,
    input_images: List[str],
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    duration: int = 5,
    negative_prompt: Optional[str] = None,
    cfg_scale: float = 0.5,
    camera_fixed: bool = True,
) -> str:
    """
    Generate video using Freepik Kling v2.5 Pro
    
    Kling v2.5 Pro is optimized for image-to-video generation with:
    - Motion control via prompts
    - Camera movement options
    - High-quality 5-second videos
    - Smooth animation transitions
    """
    ctx = config.get('configurable', {})

    return await generate_video_with_provider(
        prompt=prompt,
        resolution="720p",  # Kling outputs high quality
        duration=duration,
        aspect_ratio="16:9",  # Kling default
        model="freepik-kling-v2-5-pro",
        tool_call_id=tool_call_id,
        config=config,
        input_images=input_images,
        camera_fixed=camera_fixed,
        negative_prompt=negative_prompt,
        cfg_scale=cfg_scale,
    )


__all__ = ["generate_video_by_freepik_kling_v2_5_pro"]

