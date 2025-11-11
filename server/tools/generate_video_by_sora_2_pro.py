"""
Sora 2 Pro Video Generation Tool
High-quality video generation - ideal for production and final outputs
"""

from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig


class GenerateVideoBySora2ProInputSchema(BaseModel):
    """Input schema for Sora 2 Pro video generation"""
    
    prompt: str = Field(
        description="Required. Detailed description of the video to generate. "
        "Include shot type, subject, action, setting, and lighting for best results. "
        "Example: 'Close-up of a steaming coffee cup on a wooden table, morning light through blinds, soft depth of field.'"
    )
    resolution: str = Field(
        default="1080p",
        description="Video resolution. Options: 480p, 720p, 1080p. "
        "Note: Sora 2 models ONLY support 720x1280 (portrait) and 1280x720 (landscape). "
        "All resolutions are mapped to these sizes based on aspect ratio. Default: 1080p for Pro"
    )
    duration: int = Field(
        default=8,
        ge=1,
        le=20,
        description="Video duration in seconds. Sora supports: 4, 8, or 12 seconds (will snap to nearest). Default: 8"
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
    remix_video_id: Optional[str] = Field(
        default=None,
        description="Optional. ID of a previous Sora video to remix. "
        "Provide a new prompt describing the changes you want to make. "
        "Best for: color adjustments, style changes, adding/removing elements."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_sora_2_pro",
    description=(
        "Generate high-quality videos using OpenAI's Sora 2 Pro model. "
        "Best for: Production-quality output, marketing assets, cinematic footage, final renders. "
        "Speed: Slower (typically 5-15 minutes). Quality: Excellent. "
        "Supports text-to-video, image-to-video, and video remix. "
        "Resolution up to 1080p, duration 1-20 seconds. "
        "Use this when visual precision and polish are critical."
    ),
    args_schema=GenerateVideoBySora2ProInputSchema
)
async def generate_video_by_sora_2_pro(
    prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    resolution: str = "1080p",
    duration: int = 8,
    aspect_ratio: str = "16:9",
    input_images: Optional[list[str]] = None,
    remix_video_id: Optional[str] = None,
) -> str:
    """
    Generate a video using OpenAI's Sora 2 Pro model
    
    This is the premium version of Sora, optimized for production-quality output.
    Takes longer but produces more polished, stable results. Ideal for:
    - High-resolution cinematic footage
    - Marketing and advertising assets
    - Final production renders
    - Situations where visual precision is critical
    
    Additional feature: Video remix
    - Provide remix_video_id to modify an existing Sora video
    - Make targeted adjustments (color palette, lighting, elements)
    - Preserves structure and composition while applying changes
    
    Args:
        prompt: Detailed video description or remix instructions
        config: Runnable configuration with canvas and session context
        tool_call_id: Injected tool call identifier
        resolution: Video resolution (480p, 720p, 1080p)
        duration: Video length in seconds (1-20)
        aspect_ratio: Video dimensions (16:9, 9:16, 1:1, 4:3, 3:4)
        input_images: Optional reference images for image-to-video
        remix_video_id: Optional video ID to remix
        
    Returns:
        str: Success message with video details
    """
    from tools.video_generation.video_generation_core import generate_video_with_provider
    
    print(f'🎬 Sora 2 Pro Video Generation - tool_call_id: {tool_call_id}')
    
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    print(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    print(f'📝 Prompt: {prompt[:100]}...')
    print(f'⚙️  Settings: {resolution}, {duration}s, {aspect_ratio}')
    
    if remix_video_id:
        print(f'🔄 Remix mode: modifying video {remix_video_id}')
    
    try:
        result = await generate_video_with_provider(
            prompt=prompt,
            resolution=resolution,
            duration=duration,
            aspect_ratio=aspect_ratio,
            model="sora-2-pro",
            tool_call_id=tool_call_id,
            config=config,
            input_images=input_images,
            remix_video_id=remix_video_id,  # Pass remix parameter
        )
        
        return result
        
    except Exception as e:
        error_msg = f"Sora 2 Pro video generation failed: {str(e)}"
        print(f"❌ {error_msg}")
        raise Exception(error_msg)


__all__ = ["generate_video_by_sora_2_pro"]

