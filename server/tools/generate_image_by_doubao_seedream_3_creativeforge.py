from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider


class GenerateImageByDoubaoSeedream3InputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. If you want to edit an image, please describe what you want to edit in the prompt."
    )
    aspect_ratio: str = Field(
        description="Required. Aspect ratio of the image, only these values are allowed: 1:1, 16:9, 4:3, 3:4, 9:16. Choose the best fitting aspect ratio according to the prompt. Best ratio for posters is 3:4"
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_doubao_seedream_3_creativeforge",
    description="Generate high-quality images using Doubao Seedream 3.0 model via Replicate. This tool creates stunning, professional images from text prompts. Supports various aspect ratios (1:1, 16:9, 4:3, 3:4, 9:16) with automatic quality optimization. Use this for any image generation request - it's fast, reliable, and produces excellent results. Does NOT support input images for reference or editing (use this for text-to-image only).",
    args_schema=GenerateImageByDoubaoSeedream3InputSchema,
)
async def generate_image_by_doubao_seedream_3_creativeforge(
    prompt: str,
    aspect_ratio: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> str:
    """
    Generate an image using Doubao Seedream 3.0 model via Replicate provider
    
    This tool uses Replicate's direct API access to the Doubao Seedream 3.0 model
    for superior image quality. The provider handles aspect ratio mapping and
    includes automatic fallback mechanisms.
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')

    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model="doubao/doubao-seedream-3-0-t2i-250415",
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=None,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_doubao_seedream_3_creativeforge"]
