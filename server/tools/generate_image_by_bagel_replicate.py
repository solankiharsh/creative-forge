from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from tools.utils.image_generation_core import generate_image_with_provider
from utils.logger_config import logger


class GenerateImageByBagelInputSchema(BaseModel):
    image: str = Field(
        description="Required. URL or path to the image to edit."
    )
    prompt: str = Field(
        description="Required. The prompt describing what changes to make to the image."
    )
    task: str = Field(
        default="image-editing",
        description="Optional. Task type. Default is 'image-editing'."
    )
    cfg_img_scale: float = Field(
        default=2.0,
        description="Optional. CFG image scale. Default is 2.0."
    )
    cfg_renorm_type: str = Field(
        default="text_channel",
        description="Optional. CFG renorm type. Default is 'text_channel'."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_bagel_replicate",
    description="Edit an image using Bytedance Bagel model via Replicate. Advanced image editing with configurable parameters.",
    args_schema=GenerateImageByBagelInputSchema,
)
async def generate_image_by_bagel_replicate(
    image: str,
    prompt: str,
    task: str = "image-editing",
    cfg_img_scale: float = 2.0,
    cfg_renorm_type: str = "text_channel",
    config: RunnableConfig = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> str:
    """
    Edit an image using Bytedance Bagel model via Replicate provider
    """
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🛠️ canvas_id: {canvas_id}, session_id: {session_id}')
    
    return await generate_image_with_provider(
        canvas_id=canvas_id,
        session_id=session_id,
        provider='replicate',
        model='bytedance/bagel:7dd8def79e503990740db4704fa81af995d440fefe714958531d7044d2757c9c',
        prompt=prompt,
        aspect_ratio="1:1",  # Not used by bagel
        input_images=[image],
        task=task,
        cfg_img_scale=cfg_img_scale,
        cfg_renorm_type=cfg_renorm_type,
    )


# Export the tool for easy import
__all__ = ["generate_image_by_bagel_replicate"]

