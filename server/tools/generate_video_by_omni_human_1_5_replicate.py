from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.video_generation.video_generation_core import generate_video_with_provider
from utils.logger_config import logger


class GenerateVideoByOmniHuman15InputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for video generation. Describe what you want to see in the video."
    )
    audio: Optional[str] = Field(
        default=None,
        description="Optional. URL to audio file for lip-sync video generation."
    )
    image: Optional[str] = Field(
        default=None,
        description="Optional. URL to image file for reference in video generation."
    )
    fast_mode: bool = Field(
        default=True,
        description="Optional. Enable fast mode for faster generation. Default is True."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_omni_human_1_5_replicate",
    description="Generate videos using Bytedance Omni Human 1.5 model via Replicate. Supports audio lip-sync and image reference. Fast mode available.",
    args_schema=GenerateVideoByOmniHuman15InputSchema,
)
async def generate_video_by_omni_human_1_5_replicate(
    prompt: str,
    audio: Optional[str] = None,
    image: Optional[str] = None,
    fast_mode: bool = True,
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate a video using Bytedance Omni Human 1.5 model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    input_images = [image] if image else None
    
    return await generate_video_with_provider(
        prompt=prompt,
        resolution="720p",  # Default resolution
        duration=5,  # Default duration
        aspect_ratio="16:9",  # Default aspect ratio
        model="bytedance/omni-human-1.5",
        tool_call_id=tool_call_id,
        config=config,
        input_images=input_images,
        camera_fixed=True,
        audio=audio,
        fast_mode=fast_mode,
    )


# Export the tool for easy import
__all__ = ["generate_video_by_omni_human_1_5_replicate"]

