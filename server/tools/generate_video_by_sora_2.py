"""
Sora 2 Standard Video Generation Tool
Fast video generation with good quality - ideal for rapid iteration and prototyping
"""

from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig


class GenerateVideoBySora2InputSchema(BaseModel):
    """Input schema for Sora 2 standard video generation"""
    
    prompt: str = Field(
        description="Required. Detailed description of the video to generate. "
        "Include shot type, subject, action, setting, and lighting for best results. "
        "Example: 'Wide shot of a child flying a red kite in a grassy park, golden hour sunlight, camera slowly pans upward.'"
    )
    resolution: str = Field(
        default="720p",
        description="Video resolution. Options: 480p, 720p, 1080p. "
        "Note: Sora 2 ONLY supports 720x1280 (portrait) and 1280x720 (landscape). "
        "All resolutions are mapped to these sizes based on aspect ratio. Default: 720p"
    )
    duration: int = Field(
        default=4,
        ge=1,
        le=20,
        description="Video duration in seconds. Sora supports: 4, 8, or 12 seconds (will snap to nearest). Default: 4"
    )
    aspect_ratio: str = Field(
        default="16:9",
        description="Video aspect ratio. Options: 16:9 (landscape), 9:16 (portrait), 1:1 (square - mapped to portrait), "
        "4:3 (landscape), 3:4 (portrait). Sora natively supports 16:9 and 9:16; others are intelligently mapped. Default: 16:9"
    )
    input_images: Optional[list[str]] = Field(
        default=None,
        description="Optional. List of image URLs to use as reference for image-to-video generation. "
        "Image will be used as the first frame of the video."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_sora_2",
    description=(
        "Generate videos using OpenAI's Sora 2 model (standard version). "
        "Best for: Fast iteration, prototyping, social media content, rough cuts. "
        "Speed: Fast (typically 2-5 minutes). Quality: Good. "
        "Supports text-to-video and image-to-video generation. "
        "Resolution up to 1080p, duration 1-20 seconds."
    ),
    args_schema=GenerateVideoBySora2InputSchema
)
async def generate_video_by_sora_2(
    prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    resolution: str = "720p",
    duration: int = 5,
    aspect_ratio: str = "16:9",
    input_images: Optional[list[str]] = None,
) -> str:
    """
    Generate a video using OpenAI's Sora 2 (standard) model
    
    This is the faster version of Sora, optimized for quick iterations and prototyping.
    Good quality results in shorter time, ideal for:
    - Creative concepting and exploration
    - Social media content
    - Rapid prototyping
    - Rough cuts and previews
    
    Args:
        prompt: Detailed video description
        config: Runnable configuration with canvas and session context
        tool_call_id: Injected tool call identifier
        resolution: Video resolution (480p, 720p, 1080p)
        duration: Video length in seconds (1-20)
        aspect_ratio: Video dimensions (16:9, 9:16, 1:1, 4:3, 3:4)
        input_images: Optional reference images for image-to-video
        
    Returns:
        str: Success message with video details
    """
    from tools.video_generation.video_generation_core import generate_video_with_provider
    
    print(f'🎬 Sora 2 (Standard) Video Generation - tool_call_id: {tool_call_id}')
    
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    print(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    print(f'📝 Prompt: {prompt[:100]}...')
    print(f'⚙️  Settings: {resolution}, {duration}s, {aspect_ratio}')
    
    try:
        result = await generate_video_with_provider(
            prompt=prompt,
            resolution=resolution,
            duration=duration,
            aspect_ratio=aspect_ratio,
            model="sora-2",
            tool_call_id=tool_call_id,
            config=config,
            input_images=input_images,
        )
        
        return result
        
    except Exception as e:
        error_msg = f"Sora 2 video generation failed: {str(e)}"
        print(f"❌ {error_msg}")
        raise Exception(error_msg)


__all__ = ["generate_video_by_sora_2"]

