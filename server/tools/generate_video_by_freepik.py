from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig
from services.freepik_video_service import FreepikVideoService
from tools.video_generation.video_canvas_utils import send_video_start_notification, process_video_result
from .utils.image_utils import process_input_image


class GenerateVideoByFreepikInputSchema(BaseModel):
    prompt: str = Field(description="Required. The prompt for video generation. Describe the desired motion or animation. Should be less than 2000 characters.")
    input_images: list[str] = Field(description="Required. Images to use as the base for video animation. Pass a list of image_id here, e.g. ['im_jurheut7.png']. Only the first image will be used as the first frame.")
    duration: int = Field(default=6, description="Optional. The duration of the video in seconds. Allowed values: 6, 10. Default is 6.")
    prompt_optimizer: bool = Field(default=True, description="Optional. Whether to use the prompt optimizer. If true, the model will automatically optimize the incoming prompt to improve the generation quality.")
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool("generate_video_by_freepik", description="Generate videos using Freepik API with MiniMax Hailuo-02 768p model. Converts static images into dynamic videos with customizable motion effects.", args_schema=GenerateVideoByFreepikInputSchema)
async def generate_video_by_freepik(
    prompt: str,
    input_images: list[str],
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    duration: int = 6,
    prompt_optimizer: bool = True,
) -> str:
    """
    Generate a video using Freepik API with MiniMax Hailuo-02 768p model
    Based on: https://docs.freepik.com/api-reference/image-to-video/minimax-hailuo-02-768p/post-minimax-hailuo-02-768p
    """
    print(f'🛠️ Freepik Video Generation tool_call_id: {tool_call_id}')
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    print(f'🛠️ canvas_id {canvas_id} session_id {session_id}')

    ctx['tool_call_id'] = tool_call_id

    try:
        if not input_images or len(input_images) == 0:
            raise ValueError("input_images is required and cannot be empty. Please provide at least one image.")

        await send_video_start_notification(session_id, f"Starting Freepik video generation with MiniMax Hailuo-02 768p...")

        # Process the first image as the first frame
        first_image = input_images[0]
        processed_image = await process_input_image(first_image)
        if not processed_image:
            raise ValueError(f"Failed to process input image: {first_image}. Please check if the image exists and is valid.")

        print(f"Using first input image for Freepik video generation: {first_image}")

        # Create Freepik service and generate video
        freepik_service = FreepikVideoService()
        result = await freepik_service.generate_video(
            prompt=prompt,
            first_frame_image=processed_image,
            duration=duration,
            prompt_optimizer=prompt_optimizer,
        )

        video_url = result.get('result_url')
        if not video_url:
            raise Exception("No video URL returned from Freepik generation")

        return await process_video_result(
            video_url=video_url,
            session_id=session_id,
            canvas_id=canvas_id,
            provider_name="freepik",
        )

    except Exception as e:
        print(f"Error in Freepik video generation: {e}")
        raise e


__all__ = ["generate_video_by_freepik"]
