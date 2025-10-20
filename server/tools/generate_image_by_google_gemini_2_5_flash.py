from typing import Annotated, Optional, List
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider


class GenerateImageByGoogleGemini25FlashInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Describe the image you want to create in detail."
    )
    aspect_ratio: str = Field(
        default="1:1",
        description="Optional. Aspect ratio of the image. Allowed values: 1:1 (square), 16:9 (widescreen), 4:3 (landscape), 3:4 (portrait), 9:16 (vertical). Default: 1:1"
    )
    reference_images: Optional[List[str]] = Field(
        default=None,
        description="Optional. List of reference images (URLs or base64 encoded) to guide the generation. Useful for style transfer or composition guidance."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_google_gemini_2_5_flash",
    description="Generate high-quality images using Google's Gemini 2.5 Flash Image Preview model via native Google AI API. This cutting-edge model from Google produces stunning, detailed images from text descriptions with optional reference image support. Direct integration with Google's infrastructure for optimal performance. Perfect for creative projects, marketing materials, and professional content. Supports aspect ratios: 1:1, 16:9, 4:3, 3:4, 9:16. Can use reference images for enhanced control. Fast and reliable generation.",
    args_schema=GenerateImageByGoogleGemini25FlashInputSchema,
)
async def generate_image_by_google_gemini_2_5_flash(
    prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    aspect_ratio: str = "1:1",
    reference_images: Optional[List[str]] = None,
) -> str:
    """
    Generate an image using Gemini 2.5 Flash via native Google API
    
    This tool leverages Google's advanced Gemini 2.5 Flash Image Preview model
    directly through Google's AI API. It offers excellent quality with optional
    reference image support for guided generation and direct Google infrastructure
    access for optimal reliability.
    
    Args:
        prompt: Detailed description of the image to generate
        aspect_ratio: Image dimensions (1:1, 16:9, 4:3, 3:4, 9:16)
        reference_images: Optional list of reference images for style/composition guidance
        config: Runtime configuration with canvas and session IDs
        tool_call_id: Injected tool call identifier
        
    Returns:
        str: JSON string with image URL and metadata
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')

    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='google',
        model='gemini-2-5-flash-image-preview',
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=reference_images,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_google_gemini_2_5_flash"]

