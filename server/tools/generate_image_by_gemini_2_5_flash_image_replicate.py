from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider
from utils.logger_config import logger


class GenerateImageByGemini25FlashImageInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Describe what you want to see in the image."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_gemini_2_5_flash_image_replicate",
    description="Generate an image using Google Gemini 2.5 Flash Image model via Replicate. Fast image generation with high quality.",
    args_schema=GenerateImageByGemini25FlashImageInputSchema,
)
async def generate_image_by_gemini_2_5_flash_image_replicate(
    prompt: str,
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Generate an image using Google Gemini 2.5 Flash Image model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model='google/gemini-2.5-flash-image',
        prompt=prompt,
        aspect_ratio="1:1",  # Default aspect ratio
        input_images=None,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_gemini_2_5_flash_image_replicate"]

