from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider


class GenerateImageByFreepikSeedreamV4InputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Describe the image you want to create in detail."
    )
    aspect_ratio: str = Field(
        default="1:1",
        description="Optional. Aspect ratio of the image. Default: 1:1. Allowed values: 1:1 (square), 16:9 (widescreen), 4:3 (landscape), 3:4 (portrait), 9:16 (vertical). Choose based on the intended use. Use 1:1 if not specified."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_freepik_seedream_v4",
    description="Generate high-quality, professional images using Freepik's Seedream v4 AI model through Creative Forge. This is a state-of-the-art image generation model that produces stunning, detailed images from text descriptions. Perfect for marketing materials, social media, presentations, and creative projects. Supports aspect ratios: 1:1, 16:9, 4:3, 3:4, 9:16. Fast generation (typically 10-30 seconds). Does NOT support reference images or editing - use this for text-to-image generation only.",
    args_schema=GenerateImageByFreepikSeedreamV4InputSchema,
)
async def generate_image_by_freepik_seedream_v4(
    prompt: str,
    aspect_ratio: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> str:
    """
    Generate an image using Freepik Seedream v4 via Creative Forge provider
    
    This tool leverages Freepik's advanced Seedream v4 model for high-quality
    image generation. The Creative Forge provider handles the API integration,
    aspect ratio mapping, and includes automatic fallback mechanisms for reliability.
    
    Args:
        prompt: Detailed description of the image to generate
        aspect_ratio: Image dimensions (1:1, 16:9, 4:3, 3:4, 9:16)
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
        provider='freepik',
        model='freepik-seedream-v4',
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=None,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_freepik_seedream_v4"]

