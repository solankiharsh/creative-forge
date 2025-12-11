from typing import Annotated, Optional, List
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider


class GenerateImageByGoogleGemini3ProInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Describe the image you want to create in detail."
    )
    aspect_ratio: str = Field(
        default="1:1",
        description="Optional. Aspect ratio of the image. Allowed values: 1:1 (square), 16:9 (widescreen), 4:3 (landscape), 3:4 (portrait), 9:16 (vertical). Default: 1:1"
    )
    reference_images: Optional[List[str]] = Field(
        default=None,
        description="Optional. List of reference image file paths or IDs (e.g., 'im_xxx.png') for style/composition guidance. REQUIRED for editing tasks."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_google_gemini_3_pro",
    description="Generate high-quality images using Google's Gemini 3 Pro (Nano Banana Pro) model. This is the MOST ADVANCED image generation model available. It features superior text rendering, complex composition understanding, and realistic outputs. Supports aspect ratios: 1:1, 16:9, 4:3, 3:4, 9:16. Can use reference images for enhanced control. Use this as the DEFAULT choice for all image generation tasks unless specified otherwise.",
    args_schema=GenerateImageByGoogleGemini3ProInputSchema,
)
async def generate_image_by_google_gemini_3_pro(
    prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    aspect_ratio: str = "1:1",
    reference_images: Optional[List[str]] = None,
) -> str:
    """
    Generate an image using Gemini 3 Pro via native Google API

    This tool leverages Google's advanced Gemini 3 Pro model (Nano Banana Pro)
    directly through Google's AI API. It offers superior quality and is the 
    preferred model for all image generation tasks.
    
    Args:
        prompt: Detailed description of the image to generate
        aspect_ratio: Image dimensions (1:1, 16:9, 4:3, 3:4, 9:16)
        reference_images: Optional list of reference images for style/composition guidance
        config: Runtime configuration with canvas and session IDs
        tool_call_id: Injected tool call identifier
        
    Returns:
        str: JSON string with image URL and metadata
    """
    import logging
    logger = logging.getLogger(__name__)
    
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    
    # 🔍 DEBUG LOGGING: Log tool call details
    print("=" * 80)
    print(f"🛠️ TOOL CALL: generate_image_by_google_gemini_3_pro")
    print(f"   Prompt: {prompt[:100]}...")
    print(f"   Aspect Ratio: {aspect_ratio}")
    print(f"   Reference Images: {reference_images}")
    print(f"   Session ID: {session_id}")
    print("=" * 80)

    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='google',
        model='gemini-3-pro-image-preview',
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=reference_images,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_google_gemini_3_pro"]

