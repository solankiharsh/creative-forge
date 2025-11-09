from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig
from services.freepik_video_service import FreepikVideoService
from tools.video_generation.video_canvas_utils import send_video_start_notification, process_video_result
from .utils.image_utils import process_input_image


class GenerateVideoByFreepikEnhancedInputSchema(BaseModel):
    prompt: str = Field(description="Required. The prompt for video generation. Describe the desired motion or animation. Should be less than 2000 characters.")
    input_images: list[str] = Field(default=[], description="Optional. Images to use as the base for video animation. If empty, will generate an image from the prompt first using Freepik Imagen3.")
    duration: int = Field(default=6, description="Optional. The duration of the video in seconds. Allowed values: 6, 10. Default is 6.")
    aspect_ratio: str = Field(default="widescreen_16_9", description="Optional. The aspect ratio for image generation. Options: square_1_1, social_story_9_16, widescreen_16_9, traditional_3_4, classic_4_3. Default is widescreen_16_9.")
    prompt_optimizer: bool = Field(default=True, description="Optional. Whether to use the prompt optimizer. If true, the model will automatically optimize the incoming prompt to improve the generation quality.")
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool("generate_video_by_freepik_enhanced", description="Generate videos using Freepik API with MiniMax Hailuo-02 768p model. Can generate images from text first using Imagen3, then create videos from those images. Solves the limitation of only being able to animate Freepik library images.", args_schema=GenerateVideoByFreepikEnhancedInputSchema)
async def generate_video_by_freepik_enhanced(
    prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    input_images: list[str] = [],
    duration: int = 6,
    aspect_ratio: str = "widescreen_16_9",
    prompt_optimizer: bool = True,
) -> str:
    """
    Generate a video using Freepik API with MiniMax Hailuo-02 768p model
    Enhanced version that can generate images from text first using Imagen3
    Based on: https://docs.freepik.com/api-reference/image-to-video/minimax-hailuo-02-768p/post-minimax-hailuo-02-768p
    """
    print(f'🛠️ Freepik Enhanced Video Generation tool_call_id: {tool_call_id}')
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    print(f'🛠️ canvas_id {canvas_id} session_id {session_id}')

    ctx['tool_call_id'] = tool_call_id

    try:
        freepik_service = FreepikVideoService()

        if input_images and len(input_images) > 0:
            # Use provided images
            await send_video_start_notification(session_id, f"Starting Freepik video generation with provided images...")
            
            first_image = input_images[0]
            processed_image = await process_input_image(first_image)
            if not processed_image:
                raise ValueError(f"Failed to process input image: {first_image}. Please check if the image exists and is valid.")

            print(f"Using provided input image for Freepik video generation: {first_image}")

            result = await freepik_service.generate_video(
                prompt=prompt,
                first_frame_image=processed_image,
                duration=duration,
                prompt_optimizer=prompt_optimizer,
            )
        else:
            # Generate image from text first, then create video
            await send_video_start_notification(session_id, f"Starting Freepik video generation: First generating image from text, then creating video...")
            
            print("No input images provided. Generating image from text using Freepik Imagen3 first...")
            
            result = await freepik_service.generate_video_from_text(
                prompt=prompt,
                duration=duration,
                aspect_ratio=aspect_ratio,
                prompt_optimizer=prompt_optimizer,
            )

        video_url = result.get('result_url')
        if not video_url:
            raise Exception("No video URL returned from Freepik generation")

        return await process_video_result(
            video_url=video_url,
            session_id=session_id,
            canvas_id=canvas_id,
            provider_name="freepik_enhanced",
        )

    except Exception as e:
        print(f"Error in Freepik enhanced video generation: {e}")
        raise e


__all__ = ["generate_video_by_freepik_enhanced"]
