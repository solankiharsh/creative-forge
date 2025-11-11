from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider


class GenerateImageByRecraftV3InputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Recraft v3 is optimized for design applications with precise text placement and style consistency. Describe the image you want to create in detail."
    )
    aspect_ratio: str = Field(
        default="1:1",
        description="Optional. Aspect ratio of the image. Default: 1:1. Allowed values: 1:1 (square), 16:9 (widescreen), 4:3 (landscape), 3:4 (portrait), 9:16 (vertical). Choose based on the intended use."
    )
    input_images: list[str] | None = Field(
        default=None,
        description="Optional; Image to use as reference for editing or style transfer. Only one image is allowed, e.g. ['im_jurheut7.png']. Best for design-focused image editing and maintaining style consistency.",
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_recraft_v3",
    description="Generate high-quality images using Recraft v3 model via Replicate. Recraft v3 is a state-of-the-art text-to-image model designed for professional design workflows. It offers precise text placement, style consistency, and supports both raster and vector image generation. Use this model for design-focused image generation, accurate text positioning, and maintaining consistent styles across images.",
    args_schema=GenerateImageByRecraftV3InputSchema,
)
async def generate_image_by_recraft_v3(
    prompt: str,
    aspect_ratio: str = "1:1",
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
    input_images: list[str] | None = None,
) -> str:
    """
    Generate an image using Recraft v3 model via Replicate provider
    
    Recraft v3 is optimized for:
    - Professional design workflows
    - Precise text placement within images
    - Style consistency across generations
    - Both raster and vector image generation
    - Design-focused image editing
    """
    ctx = config.get('configurable', {}) if config else {}
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')

    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model="recraft-ai/recraft-v3",
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=input_images,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_recraft_v3"]

