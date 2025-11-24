from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider
from utils.logger_config import logger


class GenerateImageByImagen4UltraInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Describe what you want to see in the image."
    )
    aspect_ratio: str = Field(
        description="Required. Aspect ratio of the image: 1:1, 16:9, 4:3, 3:4, 9:16."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_imagen_4_ultra_replicate",
    description="Generate an image using Google Imagen 4 Ultra model via Replicate. Ultra-high quality image generation with advanced capabilities.",
    args_schema=GenerateImageByImagen4UltraInputSchema,
)
async def generate_image_by_imagen_4_ultra_replicate(
    prompt: str,
    aspect_ratio: str,
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate an image using Google Imagen 4 Ultra model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model='google/imagen-4-ultra',
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=None,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_imagen_4_ultra_replicate"]

