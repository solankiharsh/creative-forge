from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider
from utils.logger_config import logger


class GenerateImageByUpscalerInputSchema(BaseModel):
    image: str = Field(
        description="Required. URL or path to the image to upscale."
    )
    upscale_factor: str = Field(
        default="x4",
        description="Optional. Upscale factor: 'x2', 'x4', 'x8'. Default is 'x4'."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_upscaler_replicate",
    description="Upscale an image using Google Upscaler model via Replicate. Enhances image resolution by 2x, 4x, or 8x.",
    args_schema=GenerateImageByUpscalerInputSchema,
)
async def generate_image_by_upscaler_replicate(
    image: str,
    upscale_factor: str = "x4",
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Upscale an image using Google Upscaler model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model='google/upscaler',
        prompt="",  # Upscaler doesn't use prompt
        aspect_ratio="1:1",  # Not used by upscaler
        input_images=[image],
        upscale_factor=upscale_factor,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_upscaler_replicate"]

