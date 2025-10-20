"""
Freepik Wan v2.2 580p Video Generation Tool
Generate medium-quality 580p videos from images with motion and camera control
"""

from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig
from tools.video_generation.video_generation_core import generate_video_with_provider


class GenerateVideoByFreepikWanV22580pInputSchema(BaseModel):
    """Input schema for Freepik Wan v2.2 580p video generation"""
    
    prompt: str = Field(
        description="Required. Motion and camera control prompt describing the desired video animation. "
        "Example: 'Camera slowly zooms in while the subject looks at the camera and smiles'"
    )
    
    input_image: str = Field(
        description="Required. Input image for video generation. Provide image URL or file_id. "
        "This will be the starting frame of the video."
    )
    
    duration: int = Field(
        default=5,
        description="Video duration in seconds. Options: 5 or 10. Default: 5"
    )
    
    aspect_ratio: str = Field(
        default="auto",
        description="Video aspect ratio. Options: 'auto', '16:9', '9:16', '1:1'. Default: 'auto'"
    )
    
    seed: Optional[int] = Field(
        default=None,
        description="Optional random seed for reproducibility (0-2147483647)"
    )
    
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_freepik_wan_v2_2_580p",
    description=(
        "Generate 580p MEDIUM-QUALITY videos from images using Freepik Wan v2.2. "
        "Image-to-video generation with camera and motion control via prompts. "
        "Perfect for: quick animations, social media content, draft videos, "
        "and when faster processing is preferred over maximum quality. "
        "Generates 5-10 second videos in 580p (medium) quality. Supports multiple aspect ratios. "
        "Faster than 720p with good quality balance."
    ),
    args_schema=GenerateVideoByFreepikWanV22580pInputSchema,
)
async def generate_video_by_freepik_wan_v2_2_580p(
    prompt: str,
    input_image: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    duration: int = 5,
    aspect_ratio: str = "auto",
    seed: Optional[int] = None,
) -> str:
    """
    Generate 580p video using Freepik Wan v2.2
    
    Wan v2.2 580p is optimized for:
    - Balanced quality image-to-video conversion
    - Camera movement and motion control via prompts
    - 5-10 second medium-quality videos
    - Faster processing than 720p
    - Good for social media and quick content
    """
    ctx = config.get('configurable', {})

    return await generate_video_with_provider(
        prompt=prompt,
        resolution="580p",
        duration=duration,
        aspect_ratio=aspect_ratio,
        model="freepik-wan-v2-2-580p",
        tool_call_id=tool_call_id,
        config=config,
        input_images=[input_image],
        camera_fixed=False,  # Wan supports camera movement
        seed=seed,
    )


__all__ = ["generate_video_by_freepik_wan_v2_2_580p"]

