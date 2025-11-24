from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.video_generation.video_generation_core import generate_video_with_provider
from utils.logger_config import logger


class GenerateVideoByOmniHumanInputSchema(BaseModel):
    audio: str = Field(
        description="Required. URL to audio file for lip-sync video generation."
    )
    image: str = Field(
        description="Required. URL to image file for reference in video generation."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_omni_human_replicate",
    description="Generate videos using Bytedance Omni Human model via Replicate. Creates lip-sync videos from audio and image inputs.",
    args_schema=GenerateVideoByOmniHumanInputSchema,
)
async def generate_video_by_omni_human_replicate(
    audio: str,
    image: str,
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate a video using Bytedance Omni Human model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    return await generate_video_with_provider(
        prompt="",  # Omni Human doesn't use prompt, only audio and image
        resolution="720p",  # Default resolution
        duration=5,  # Default duration
        aspect_ratio="16:9",  # Default aspect ratio
        model="bytedance/omni-human",
        tool_call_id=tool_call_id,
        config=config,
        input_images=[image],
        camera_fixed=True,
        audio=audio,
    )


# Export the tool for easy import
__all__ = ["generate_video_by_omni_human_replicate"]

