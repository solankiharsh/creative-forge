from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider
from utils.logger_config import logger


class GenerateImageByImagen3FastInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Describe what you want to see in the image."
    )
    aspect_ratio: str = Field(
        description="Required. Aspect ratio of the image: 1:1, 16:9, 4:3, 3:4, 9:16."
    )
    safety_filter_level: str = Field(
        default="block_medium_and_above",
        description="Optional. Safety filter level: 'block_medium_and_above' or 'block_high_only'. Default is 'block_medium_and_above'."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_imagen_3_fast_replicate",
    description="Generate an image using Google Imagen 3 Fast model via Replicate. Fast image generation with safety filtering options.",
    args_schema=GenerateImageByImagen3FastInputSchema,
)
async def generate_image_by_imagen_3_fast_replicate(
    prompt: str,
    aspect_ratio: str,
    safety_filter_level: str = "block_medium_and_above",
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate an image using Google Imagen 3 Fast model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model='google/imagen-3-fast',
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=None,
        safety_filter_level=safety_filter_level,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_imagen_3_fast_replicate"]

