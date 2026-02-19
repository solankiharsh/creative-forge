from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.video_generation.video_generation_core import generate_video_with_provider
from utils.logger_config import logger


class GenerateVideoByMinimaxInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for video generation. Describe what you want to see in the video."
    )
    prompt_optimizer: bool = Field(
        default=True,
        description="Enable prompt optimization for better video quality. Defaults to True."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_minimax_replicate",
    description="Generate videos using Minimax Video-01 model via Replicate. High-quality, free video generation.",
    args_schema=GenerateVideoByMinimaxInputSchema,
)
async def generate_video_by_minimax_replicate(
    prompt: str,
    prompt_optimizer: bool = True,
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate a video using Minimax Video-01 via Replicate provider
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
        model="minimax/video-01",
        tool_call_id=tool_call_id,
        config=config,
        input_images=None,
        camera_fixed=True,
        prompt_optimizer=prompt_optimizer,  # Pass through to provider
    )


# Export the tool for easy import
__all__ = ["generate_video_by_minimax_replicate"]
