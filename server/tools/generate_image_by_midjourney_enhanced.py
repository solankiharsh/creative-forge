from typing import Annotated, List, Dict, Any, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from services.discord_midjourney_service import discord_midjourney_service
from tools.utils.image_canvas_utils import (
    save_image_to_canvas,
    send_image_start_notification,
    send_image_error_notification,
)
from common import DEFAULT_PORT
import os
from tools.utils.image_utils import (
    get_image_info_and_save,
    generate_image_id,
    process_input_image,
)
from services.config_service import FILES_DIR
import asyncio
from utils.logger_config import logger


class GenerateImageByMidjourneyEnhancedInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for image generation. Describe what you want to see in the image. Be specific and detailed for better results."
    )
    input_images: List[str] | None = Field(
        default=None,
        description="Optional. A list of image URLs to use as input for image-to-image generation. If provided, the images will be used as input for the image generation.",
    )
    aspect_ratio: str = Field(
        default="1:1",
        description="Optional. Aspect ratio for the generated image. Options: 1:1, 16:9, 9:16, 4:3, 3:4, 2:3, 3:2. Default is 1:1."
    )
    style: str = Field(
        default="",
        description="Optional. Style parameters for Midjourney. Examples: --v 6 (version 6), --style raw (raw style), --chaos 50 (chaos level), --quality 2 (quality level)."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_image_by_midjourney_enhanced",
    description="Generate high-quality images using Midjourney model via Discord bot. This is an enhanced version that supports advanced parameters, image-to-image generation, and better error handling. Returns multiple images and saves them to canvas.",
    args_schema=GenerateImageByMidjourneyEnhancedInputSchema,
)
async def generate_image_by_midjourney_enhanced(
    prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    input_images: List[str] | None = None,
    aspect_ratio: str = "1:1",
    style: str = "",
) -> str:
    """
    Generate images using Midjourney model via Discord bot with enhanced features
    """
    logger.debug(f'🎨 Enhanced Midjourney Image Generation tool_call_id: {tool_call_id}')
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    logger.debug(f'🎨 canvas_id: {canvas_id}, session_id: {session_id}')

    # Inject the tool call id into the context
    ctx['tool_call_id'] = tool_call_id

    try:
        # Send start notification
        await send_image_start_notification(
            session_id, f"Starting enhanced Midjourney image generation..."
        )

        # Check if Discord Midjourney service is configured
        if not discord_midjourney_service.is_configured():
            raise Exception("Discord Midjourney service is not properly configured. Please check your Discord bot token, channel ID, and guild ID in the configuration.")

        # Process input images if provided (only use the first one)
        processed_input_images = None
        if input_images and len(input_images) > 0:
            # Only process the first image
            first_image = input_images[0]
            processed_image = await process_input_image(first_image)
            if processed_image:
                processed_input_images = [processed_image]
                logger.info(f"Using input image for Midjourney generation: {first_image}")
            else:
                raise ValueError(
                    f"Failed to process input image: {first_image}. Please check if the image exists and is valid."
                )

        # Enhance the prompt with aspect ratio and style parameters
        enhanced_prompt = prompt
        
        # Add aspect ratio if specified
        if aspect_ratio and aspect_ratio != "1:1":
            aspect_ratio_map = {
                "16:9": "--ar 16:9",
                "9:16": "--ar 9:16", 
                "4:3": "--ar 4:3",
                "3:4": "--ar 3:4",
                "2:3": "--ar 2:3",
                "3:2": "--ar 3:2",
                "1:1": "--ar 1:1"
            }
            if aspect_ratio in aspect_ratio_map:
                enhanced_prompt += f" {aspect_ratio_map[aspect_ratio]}"
        
        # Add style parameters if specified
        if style:
            enhanced_prompt += f" {style}"

        logger.info(f"🎨 Enhanced prompt: {enhanced_prompt}")

        # Generate image using Discord Midjourney service
        result = await discord_midjourney_service.generate_image(
            prompt=enhanced_prompt,
            input_image_url=processed_input_images[0] if processed_input_images else None,
        )

        if not result:
            raise Exception("No result returned from Discord Midjourney generation")

        if result.get('error'):
            raise Exception(f"Discord Midjourney generation failed: {result['error']}")

        # Process multiple images from the result
        images = result.get('images', [])
        if not images or len(images) == 0:
            raise Exception("No images found in Discord Midjourney result")

        logger.info(f"🎨 Midjourney generated {len(images)} images")

        # Save all images to canvas and collect results
        saved_images: List[Dict[str, Any]] = []
        for i, image_data in enumerate(images):
            try:
                image_url = image_data.get('url')
                if not image_url:
                    logger.warning(f"Warning: No URL found for image {i}")
                    continue

                # Download and save the image
                image_id = generate_image_id()
                mime_type, width, height, extension = await get_image_info_and_save(
                    image_url,
                    os.path.join(FILES_DIR, f'{image_id}'),
                    metadata={
                        "prompt": enhanced_prompt,
                        "model": "midjourney-discord",
                        "image_index": i,
                        "total_images": len(images),
                        "original_url": image_url,
                        "file_size": image_data.get('file_size'),
                        "content_type": image_data.get('content_type'),
                        "aspect_ratio": aspect_ratio,
                        "style": style,
                        "message_id": image_data.get('message_id'),
                    },
                )

                filename = f'{image_id}.{extension}'

                # Save to canvas
                canvas_image_url = await save_image_to_canvas(
                    session_id, canvas_id, filename, mime_type, width, height
                )

                # Add to saved images list
                saved_images.append(
                    {
                        "image_id": filename,
                        "url": canvas_image_url,
                        "index": i,
                        "original_data": image_data,
                    }
                )

                logger.info(f"🎨 Saved image {i+1}/{len(images)}: {filename}")

            except Exception as e:
                logger.error(f"Error saving image {i}: {e}")
                # Continue with other images even if one fails
                continue

        if not saved_images:
            raise Exception("Failed to save any images from Midjourney generation")

        # Create result message with all saved images
        image_links: List[str] = []
        for saved_image in saved_images:
            image_links.append(
                f"![image_{saved_image['index']+1}: {saved_image['image_id']}](http://localhost:{DEFAULT_PORT}{saved_image['url']})"
            )

        result_message = (
            f"🎨 Enhanced Midjourney generated {len(saved_images)} images successfully:\n\n"
            + "\n\n".join(image_links) + 
            f"\n\n**Prompt used:** {enhanced_prompt}\n"
            f"**Aspect Ratio:** {aspect_ratio}\n"
            f"**Style Parameters:** {style if style else 'None'}\n"
            f"**Command Message ID:** {result.get('command_message_id', 'N/A')}"
        )

        logger.success(f"🎨 Enhanced Midjourney generation completed: {len(saved_images)} images saved")
        return result_message

    except Exception as e:
        error_message = f"Error in enhanced Midjourney image generation: {str(e)}"
        logger.error(f"🎨 {error_message}")

        # Send error notification
        await send_image_error_notification(session_id, error_message)

        raise e


# Additional tools for Midjourney operations

class MidjourneyVariationsInputSchema(BaseModel):
    message_id: str = Field(description="ID of the Midjourney message containing the images")
    image_index: int = Field(default=0, description="Index of the image to generate variations for (0-3)")
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_midjourney_variations",
    description="Generate variations of an existing Midjourney image. Use this after generating images to create variations of a specific image.",
    args_schema=MidjourneyVariationsInputSchema,
)
async def generate_midjourney_variations(
    message_id: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    image_index: int = 0,
) -> str:
    """
    Generate variations of an existing Midjourney image
    """
    logger.debug(f'🎨 Midjourney Variations tool_call_id: {tool_call_id}')
    
    try:
        result = await discord_midjourney_service.generate_variations(message_id, image_index)
        
        if result.get('error'):
            raise Exception(f"Failed to generate variations: {result['error']}")
            
        return f"✅ Variation request sent for image {image_index + 1}. Use button {result.get('button')} to generate variations."
        
    except Exception as e:
        error_message = f"Error generating Midjourney variations: {str(e)}"
        logger.error(f"🎨 {error_message}")
        raise e


class MidjourneyUpscaleInputSchema(BaseModel):
    message_id: str = Field(description="ID of the Midjourney message containing the images")
    image_index: int = Field(default=0, description="Index of the image to upscale (0-3)")
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "upscale_midjourney_image",
    description="Upscale an existing Midjourney image to higher resolution. Use this after generating images to upscale a specific image.",
    args_schema=MidjourneyUpscaleInputSchema,
)
async def upscale_midjourney_image(
    message_id: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    image_index: int = 0,
) -> str:
    """
    Upscale an existing Midjourney image
    """
    logger.debug(f'🎨 Midjourney Upscale tool_call_id: {tool_call_id}')
    
    try:
        result = await discord_midjourney_service.upscale_image(message_id, image_index)
        
        if result.get('error'):
            raise Exception(f"Failed to upscale image: {result['error']}")
            
        return f"✅ Upscale request sent for image {image_index + 1}. Use button {result.get('button')} to upscale the image."
        
    except Exception as e:
        error_message = f"Error upscaling Midjourney image: {str(e)}"
        logger.error(f"🎨 {error_message}")
        raise e


# Export the tools for easy import
__all__ = [
    "generate_image_by_midjourney_enhanced",
    "generate_midjourney_variations", 
    "upscale_midjourney_image"
]
