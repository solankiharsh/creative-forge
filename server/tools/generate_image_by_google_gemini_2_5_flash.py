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
        description="REQUIRED for editing. When user provides <input_images><image file_id='im_xxx.png'/> in their message, extract the file_id value and pass it here: reference_images=['im_xxx.png']. Example: file_id='im_abc123.png' → reference_images=['im_abc123.png']. DO NOT convert to URL - file_id is the correct format. The system automatically downloads and processes file_id. Best for: Removing objects/text, Editing specific parts, Style transfer, etc."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_google_gemini_2_5_flash",
    description="Generate or EDIT images using Google Gemini 2.5 Flash (Nano Banana). MANDATORY FOR EDITING: When user provides <input_images><image file_id='im_xxx.png'/> in their message, you MUST extract the file_id value (e.g., 'im_xxx.png') and pass it in reference_images=['im_xxx.png']. DO NOT refuse - file_id is the CORRECT format. DO NOT ask for URL - file_id works directly. The system automatically downloads file_id from canvas and processes it. Example: User says 'remove text' with file_id='im_abc.png' → call this tool with reference_images=['im_abc.png']. Supports aspect ratios: 1:1, 16:9, 4:3, 3:4, 9:16.",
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
    Generate an image using Gemini 2.0 Flash via native Google API

    This tool leverages Google's advanced Gemini 2.0 Flash Experimental model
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
    import logging
    logger = logging.getLogger(__name__)
    
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    
    # 🔍 DEBUG LOGGING: Log tool call details
    print("=" * 80)
    print("🍌 NANO BANANA TOOL CALL - DEBUG INFO")
    print("=" * 80)
    print(f"Tool Call ID: {tool_call_id}")
    print(f"Canvas ID: {canvas_id}")
    print(f"Session ID: {session_id}")
    print(f"Prompt: {prompt[:200]}...")
    print(f"Aspect Ratio: {aspect_ratio}")
    print(f"Reference Images Received: {reference_images}")
    print(f"Reference Images Type: {type(reference_images)}")
    if reference_images:
        for i, ref_img in enumerate(reference_images):
            print(f"  [{i+1}] Type: {type(ref_img)}, Value: {ref_img[:100] if isinstance(ref_img, str) else ref_img}")
            print(f"      Is file_id: {not (isinstance(ref_img, str) and (ref_img.startswith('http://') or ref_img.startswith('https://') or ref_img.startswith('data:image/')))}")
    print("=" * 80)
    logger.info(f"🍌 Nano Banana tool called with {len(reference_images) if reference_images else 0} reference image(s)")
    
    # Optional PraisonAI debugging (if enabled)
    try:
        from tools.debug_nano_banana_tool import debug_nano_banana_call, should_debug
        if should_debug():
            print("🔍 PraisonAI debugging enabled - analyzing tool call...")
            await debug_nano_banana_call(
                tool_call_id=tool_call_id,
                prompt=prompt,
                reference_images=reference_images,
                canvas_id=canvas_id,
                session_id=session_id,
                aspect_ratio=aspect_ratio,
            )
    except ImportError:
        pass  # Debug tool not available, continue normally
    except Exception as e:
        print(f"⚠️ Debug tool error (non-fatal): {e}")

    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='gemini',
        model='gemini-2.5-flash-image-preview',
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        input_images=reference_images,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_google_gemini_2_5_flash"]

