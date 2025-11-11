"""
Freepik Minimax Hailuo 02 1080p Video Generation Tool
Generate high-quality videos from text or images with keyframe control
"""

from typing import Annotated, List, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig
from tools.video_generation.video_generation_core import generate_video_with_provider


class GenerateVideoByFreepikMinimaxHailuo1080pInputSchema(BaseModel):
    """Input schema for Freepik Minimax Hailuo 02 1080p video generation"""
    
    prompt: str = Field(
        description="Required. Video generation prompt describing the scene, action, and desired outcome. "
        "Example: 'A serene landscape with clouds moving slowly across the sky at sunset'"
    )
    
    input_images: Optional[List[str]] = Field(
        default=None,
        description="Optional. Input images for keyframe-based generation. "
        "Provide 1 image (first frame) or 2 images (first + last frame) for guided video generation. "
        "Leave empty for pure text-to-video."
    )
    
    duration: int = Field(
        default=6,
        description="Video duration in seconds. Minimax Hailuo 02 generates 6-second videos. Default: 6"
    )
    
    prompt_optimizer: bool = Field(
        default=True,
        description="Enable automatic prompt enhancement for better results. Highly recommended. Default: True"
    )
    
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_freepik_minimax_hailuo_1080p",
    description=(
        "Generate 1080p HIGH-QUALITY videos from text or images using Freepik Minimax Hailuo 02. "
        "Supports: (1) Text-to-video - create videos from scratch, (2) Image-to-video with keyframes - "
        "guide video generation with start/end frames. "
        "Perfect for: professional content, high-res storytelling, marketing videos, cinematic scenes. "
        "Generates 6-second videos in FULL HD 1080p quality. Includes automatic prompt optimization."
    ),
    args_schema=GenerateVideoByFreepikMinimaxHailuo1080pInputSchema,
)
async def generate_video_by_freepik_minimax_hailuo_1080p(
    prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    input_images: Optional[List[str]] = None,
    duration: int = 6,
    prompt_optimizer: bool = True,
) -> str:
    """
    Generate video using Freepik Minimax Hailuo 02 1080p
    
    Minimax Hailuo 02 1080p is optimized for:
    - High-quality text-to-video generation
    - Image-to-video with keyframe control
    - 6-second FULL HD 1080p videos
    - Automatic prompt enhancement
    - Professional-grade output
    """
    ctx = config.get('configurable', {})

    return await generate_video_with_provider(
        prompt=prompt,
        resolution="1080p",
        duration=duration,
        aspect_ratio="16:9",  # Minimax default
        model="freepik-minimax-hailuo-02-1080p",
        tool_call_id=tool_call_id,
        config=config,
        input_images=input_images if input_images else None,
        camera_fixed=True,  # Not used by Minimax but required by interface
        prompt_optimizer=prompt_optimizer,
    )


__all__ = ["generate_video_by_freepik_minimax_hailuo_1080p"]

