"""
Generate Sketch Image Tool
Generates images from visual descriptions created by generate_sketch_description.

This tool takes a visual description and creates an actual marketing image using
creative-forge's image generation system.
"""

from pydantic import BaseModel, Field
from typing import Optional, Annotated
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import InjectedToolCallId
from utils.sketch_generator import generate_sketch_image
from utils.logger_config import logger


class GenerateSketchImageInput(BaseModel):
    """Input schema for generating sketch images"""
    
    visual_description: str = Field(
        description="The visual description to generate an image from. This should be a detailed description of the marketing advertisement visual, including imagery, style, copy placement, composition, colors, mood, and atmosphere. Typically comes from generate_sketch_description tool."
    )
    model: Optional[str] = Field(
        default=None,
        description="Image generation model to use. If not specified, uses default image model from config."
    )
    aspect_ratio: str = Field(
        default="1:1",
        description="Image aspect ratio. Allowed values: 1:1 (square), 16:9 (widescreen), 4:3 (landscape), 3:4 (portrait), 9:16 (vertical). Default: 1:1"
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_sketch_image",
    description="""
Generate a marketing image from a visual description.

This tool takes a detailed visual description (typically from generate_sketch_description) and creates an actual marketing image using AI image generation.

Use this tool when:
- You have a visual description and want to create the actual image
- You need to visualize a campaign concept
- You want to generate marketing materials from text descriptions

The tool:
- Takes a visual description as input
- Generates an image using the specified model and aspect ratio
- Returns the generated image URL/result

Example workflow:
1. User provides campaign concept
2. Call generate_sketch_description to get visual description
3. Call generate_sketch_image with the visual description to create the image

Supported aspect ratios:
- 1:1 (square) - Default, good for social media
- 16:9 (widescreen) - Good for banners and headers
- 4:3 (landscape) - Good for traditional ads
- 3:4 (portrait) - Good for mobile/social stories
- 9:16 (vertical) - Good for mobile stories and vertical ads
""",
    args_schema=GenerateSketchImageInput,
)
async def generate_sketch_image_tool(
    visual_description: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    model: Optional[str] = None,
    aspect_ratio: str = "1:1",
) -> str:
    """
    Generate a marketing image from a visual description.
    
    This tool takes a visual description and creates an actual image using
    creative-forge's unified image generation system.
    
    Args:
        visual_description: Detailed visual description of the marketing ad
        config: Runtime configuration (contains canvas_id, session_id)
        tool_call_id: Injected tool call identifier
        model: Image generation model (optional)
        aspect_ratio: Image aspect ratio (default: "1:1")
        
    Returns:
        Image generation result message with URL
    """
    try:
        logger.info(f"🖼️ Generating sketch image from visual description (length: {len(visual_description)} chars)")
        
        # Get context from config
        ctx = config.get('configurable', {})
        canvas_id = ctx.get('canvas_id', '')
        session_id = ctx.get('session_id', '')
        
        if not canvas_id or not session_id:
            raise ValueError("canvas_id and session_id are required for image generation")
        
        logger.info(f"🖼️ Canvas ID: {canvas_id}, Session ID: {session_id}, Model: {model}, Aspect Ratio: {aspect_ratio}")
        
        # Call the sketch image generator utility
        result = await generate_sketch_image(
            sketch_visual_description=visual_description,
            canvas_id=canvas_id,
            session_id=session_id,
            model=model,
            aspect_ratio=aspect_ratio,
        )
        
        logger.info(f"✅ Sketch image generated successfully")
        
        return result
        
    except Exception as e:
        logger.exception(f"❌ Error generating sketch image: {e}")
        return f"Error generating sketch image: {str(e)}"

