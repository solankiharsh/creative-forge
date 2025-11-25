from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.video_generation.video_generation_core import generate_video_with_provider
from utils.logger_config import logger


class GenerateVideoByVeo31FastInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for video generation. Describe what you want to see in the video."
    )
    resolution: str = Field(
        default="720p",
        description="Optional. Video resolution: '720p' or '1080p'. Default is '720p'."
    )
    input_image: Optional[str] = Field(
        default=None,
        description="Optional. Input image URL for image-to-video generation."
    )
    last_frame: Optional[str] = Field(
        default=None,
        description="Optional. Last frame URL for video continuation."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_veo_3_1_fast_replicate",
    description="Generate high-quality videos using Google Veo 3.1 Fast model via Replicate. Fast video generation with image input and continuation support.",
    args_schema=GenerateVideoByVeo31FastInputSchema,
)
async def generate_video_by_veo_3_1_fast_replicate(
    prompt: str,
    resolution: str = "720p",
    input_image: Optional[str] = None,
    last_frame: Optional[str] = None,
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate a video using Google Veo 3.1 Fast model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    input_images = [input_image] if input_image else None
    
    return await generate_video_with_provider(
        prompt=prompt,
        resolution=resolution,
        duration=5,  # Default duration
        aspect_ratio="16:9",  # Default aspect ratio
        model="google/veo-3.1-fast",
        tool_call_id=tool_call_id,
        config=config,
        input_images=input_images,
        camera_fixed=True,
        last_frame=last_frame,
    )


# Export the tool for easy import
__all__ = ["generate_video_by_veo_3_1_fast_replicate"]

