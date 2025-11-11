from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider
from utils.logger_config import logger


class GenerateImageByFreepikImagen3InputSchema(BaseModel):
    prompt: str = Field(description="Required. The prompt for image generation. Describe what you want to see in the image.")
    num_images: int = Field(default=1, description="Optional. Number of images to generate. Valid values: 1-4. Default is 1.")
    aspect_ratio: str = Field(default="square_1_1", description="Optional. The aspect ratio of the image. Options: square_1_1, social_story_9_16, widescreen_16_9, traditional_3_4, classic_4_3. Default is square_1_1.")
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool("generate_image_by_freepik_imagen3", description="Generate images using Freepik API with Imagen3 model. Creates high-quality images from text descriptions that can be used for video generation.", args_schema=GenerateImageByFreepikImagen3InputSchema)
async def generate_image_by_freepik_imagen3(
    prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    num_images: int = 1,
    aspect_ratio: str = "square_1_1",
) -> str:
    """
    Generate an image using Freepik API with Imagen3 model
    Based on: https://docs.freepik.com/api-reference/text-to-image/imagen3/post-imagen3
    """
    logger.debug(f'🛠️ Freepik Imagen3 Image Generation tool_call_id: {tool_call_id}')
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')

    ctx['tool_call_id'] = tool_call_id

    # Use the standard image generation core
    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='freepik',
        model='imagen3',
        prompt=prompt,
        aspect_ratio=aspect_ratio,
    )


__all__ = ["generate_image_by_freepik_imagen3"]
