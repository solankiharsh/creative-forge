from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider


class GenerateImageByQwenImageInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Qwen Image excels at complex text rendering and precise image editing. Describe the image you want to create in detail."
    )
    aspect_ratio: str = Field(
        default="1:1",
        description="Optional. Aspect ratio of the image. Default: 1:1. Allowed values: 1:1 (square), 16:9 (widescreen), 4:3 (landscape), 3:4 (portrait), 9:16 (vertical). Choose based on the intended use."
    )
    input_images: list[str] | None = Field(
        default=None,
        description="Optional; Image to use as reference for editing. Only one image is allowed, e.g. ['im_jurheut7.png']. Best for image editing cases like: Editing specific parts of the image, Removing specific objects, Maintaining visual elements across scenes, etc.",
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_qwen_image",
    description="Generate high-quality images using Qwen Image model via Replicate. Qwen Image excels at complex text rendering, precise image editing, and exceptional composition abilities. Supports text-to-image generation and image editing with reference images. Use this model when you need accurate text rendering within images or complex image compositions.",
    args_schema=GenerateImageByQwenImageInputSchema,
)
async def generate_image_by_qwen_image(
    prompt: str,
    aspect_ratio: str = "1:1",
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
    input_images: list[str] | None = None,
) -> str:
    """
    Generate an image using Qwen Image model via Replicate provider
    
    Qwen Image is known for:
    - Exceptional text rendering within images
    - Precise image editing capabilities
    - Complex composition abilities
    - High-fidelity image generation
    """
    ctx = config.get('configurable', {}) if config else {}
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')

    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model="qwen/qwen-image",
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=input_images,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_qwen_image"]

