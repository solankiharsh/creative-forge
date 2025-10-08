from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig
from services.freepik_image_service import FreepikImageService
from tools.utils.image_canvas_utils import send_image_start_notification, generate_new_image_element, save_image_to_canvas
from services.websocket_service import send_to_websocket
import json


class GenerateImageByFreepikImagen3InputSchema(BaseModel):
    prompt: str = Field(description="Required. The prompt for image generation. Describe what you want to see in the image.")
    num_images: int = Field(default=1, description="Optional. Number of images to generate. Valid values: 1-4. Default is 1.")
    aspect_ratio: str = Field(default="square_1_1", description="Optional. The aspect ratio of the image. Options: square_1_1, social_story_9_16, widescreen_16_9, traditional_3_4, classic_4_3. Default is square_1_1.")
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool("generate_image_by_freepik_imagen3", description="Generate images using Freepik API with Imagen3 model. Creates high-quality images from text descriptions that can be used for video generation.", args_schema=GenerateImageByFreepikImagen3InputSchema)
async def generate_image_by_freepik_imagen3(
    prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    num_images: int = 1,
    aspect_ratio: str = "square_1_1",
) -> str:
    """
    Generate an image using Freepik API with Imagen3 model
    Based on: https://docs.freepik.com/api-reference/text-to-image/imagen3/post-imagen3
    """
    print(f'🛠️ Freepik Imagen3 Image Generation tool_call_id: {tool_call_id}')
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    print(f'🛠️ canvas_id {canvas_id} session_id {session_id}')

    ctx['tool_call_id'] = tool_call_id

    try:
        await send_image_start_notification(session_id, f"Starting Freepik Imagen3 image generation...")

        # Create Freepik image service and generate image
        freepik_service = FreepikImageService()
        result = await freepik_service.generate_image(
            prompt=prompt,
            num_images=num_images,
            aspect_ratio=aspect_ratio,
        )

        result_urls = result.get('result_urls', [])
        if not result_urls:
            raise Exception("No image URLs returned from Freepik generation")

        # Process the first image result
        image_url = result_urls[0]
        
        # Generate new image element and save to canvas
        image_element = await generate_new_image_element(
            image_url=image_url,
            canvas_id=canvas_id,
            session_id=session_id,
        )
        
        await save_image_to_canvas(
            canvas_id=canvas_id,
            session_id=session_id,
            image_element=image_element,
        )

        # Send success notification
        await send_to_websocket(
            session_id,
            {
                'type': 'image_generated',
                'canvas_id': canvas_id,
                'image_id': image_element['id'],
                'image_url': image_url,
            },
        )

        return f"image generated successfully ![image_id: {image_element['id']}]({image_url})"

    except Exception as e:
        print(f"Error in Freepik Imagen3 image generation: {e}")
        raise e


__all__ = ["generate_image_by_freepik_imagen3"]
