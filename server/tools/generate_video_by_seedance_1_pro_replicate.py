from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.video_generation.video_generation_core import generate_video_with_provider
from utils.logger_config import logger


class GenerateVideoBySeedance1ProInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for video generation. Describe what you want to see in the video. Can include camera movement instructions in brackets like [Ground-level follow shot]."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_seedance_1_pro_replicate",
    description="Generate high-quality videos using Bytedance Seedance 1 Pro model via Replicate. Supports camera movement instructions in prompts.",
    args_schema=GenerateVideoBySeedance1ProInputSchema,
)
async def generate_video_by_seedance_1_pro_replicate(
    prompt: str,
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate a video using Bytedance Seedance 1 Pro model via Replicate provider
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
        model="bytedance/seedance-1-pro",
        tool_call_id=tool_call_id,
        config=config,
        input_images=None,
        camera_fixed=True,
    )


# Export the tool for easy import
__all__ = ["generate_video_by_seedance_1_pro_replicate"]

