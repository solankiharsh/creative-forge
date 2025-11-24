from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.video_generation.video_generation_core import generate_video_with_provider
from utils.logger_config import logger


class GenerateVideoByVeo31InputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for video generation. Describe what you want to see in the video."
    )
    reference_images: Optional[list[str]] = Field(
        default=None,
        description="Optional. List of reference image URLs for video generation with style transfer."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_veo_3_1_replicate",
    description="Generate high-quality videos using Google Veo 3.1 model via Replicate. High-quality video generation with reference images for style transfer.",
    args_schema=GenerateVideoByVeo31InputSchema,
)
async def generate_video_by_veo_3_1_replicate(
    prompt: str,
    reference_images: Optional[list[str]] = None,
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate a video using Google Veo 3.1 model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    return await generate_video_with_provider(
        prompt=prompt,
        resolution="720p",  # Default resolution
        duration=5,  # Default duration
        aspect_ratio="16:9",  # Default aspect ratio
        model="google/veo-3.1",
        tool_call_id=tool_call_id,
        config=config,
        input_images=reference_images,
        camera_fixed=True,
    )


# Export the tool for easy import
__all__ = ["generate_video_by_veo_3_1_replicate"]

