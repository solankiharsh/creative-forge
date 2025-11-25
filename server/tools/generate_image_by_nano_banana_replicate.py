from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider
from utils.logger_config import logger


class GenerateImageByNanoBananaInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Describe what you want to see in the image."
    )
    aspect_ratio: str = Field(
        default="match_input_image",
        description="Optional. Aspect ratio of the image. Use 'match_input_image' if providing input images, otherwise use: 1:1, 16:9, 4:3, 3:4, 9:16."
    )
    output_format: str = Field(
        default="jpg",
        description="Optional. Output format: 'jpg' or 'png'. Default is 'jpg'."
    )
    input_images: Optional[list[str]] = Field(
        default=None,
        description="Optional. List of input image URLs for reference. Supports multiple images."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_nano_banana_replicate",
    description="Generate an image using Google Nano Banana model via Replicate. This model supports multiple input images for style transfer and reference. Use image_input parameter to provide reference images.",
    args_schema=GenerateImageByNanoBananaInputSchema,
)
async def generate_image_by_nano_banana_replicate(
    prompt: str,
    aspect_ratio: str = "match_input_image",
    output_format: str = "jpg",
    input_images: Optional[list[str]] = None,
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate an image using Google Nano Banana model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model='google/nano-banana',
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=input_images,
        output_format=output_format,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_nano_banana_replicate"]

