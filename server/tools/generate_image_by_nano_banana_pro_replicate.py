from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider
from utils.logger_config import logger


class GenerateImageByNanoBananaProInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Describe what you want to see in the image."
    )
    aspect_ratio: str = Field(
        description="Required. Aspect ratio of the image: 1:1, 16:9, 4:3, 3:4, 9:16."
    )
    output_format: str = Field(
        default="png",
        description="Optional. Output format: 'jpg' or 'png'. Default is 'png'."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_nano_banana_pro_replicate",
    description="Generate an image using Google Nano Banana Pro model via Replicate. High-quality image generation with advanced capabilities.",
    args_schema=GenerateImageByNanoBananaProInputSchema,
)
async def generate_image_by_nano_banana_pro_replicate(
    prompt: str,
    aspect_ratio: str,
    output_format: str = "png",
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate an image using Google Nano Banana Pro model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model='google/nano-banana-pro',
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=None,
        output_format=output_format,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_nano_banana_pro_replicate"]

