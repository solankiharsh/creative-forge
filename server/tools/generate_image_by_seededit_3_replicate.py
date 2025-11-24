from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider
from utils.logger_config import logger


class GenerateImageBySeededit3InputSchema(BaseModel):
    image: str = Field(
        description="Required. URL or path to the image to edit."
    )
    prompt: str = Field(
        description="Required. The prompt describing what changes to make to the image."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_seededit_3_replicate",
    description="Edit an image using Bytedance Seededit 3.0 model via Replicate. Advanced image editing with text prompts.",
    args_schema=GenerateImageBySeededit3InputSchema,
)
async def generate_image_by_seededit_3_replicate(
    image: str,
    prompt: str,
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Edit an image using Bytedance Seededit 3.0 model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model='bytedance/seededit-3.0',
        prompt=prompt,
        aspect_ratio="1:1",  # Not used by seededit
        input_images=[image],
    )


# Export the tool for easy import
__all__ = ["generate_image_by_seededit_3_replicate"]

