from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from services.freepik_service import FreepikService
from tools.video_generation.video_canvas_utils import (
    send_video_start_notification,
    process_video_result,
)
from .utils.image_utils import process_input_image


class GenerateVideoByFreepikInputSchema(BaseModel):
    prompt: str = Field(
        description="Required. The prompt for video generation. Describe the motion and changes you want to see in the video."
    )
    motion_strength: str = Field(
        default="medium",
        description="Optional. Motion intensity for the video animation. Allowed values: low, medium, high",
    )
    aspect_ratio: str = Field(
        default="16:9",
        description="Optional. The aspect ratio of the video. Allowed values: 16:9, 9:16, 1:1",
    )
    duration: int = Field(
        default=5,
        description="Optional. The duration of the video in seconds. Default is 5 seconds.",
    )
    input_images: list[str] = Field(
        description="Required. Images to animate. Pass a list of image_id here, e.g. ['im_jurheut7.png']. Only the first image will be used."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_video_by_freepik",
    description="Generate videos using Freepik API by animating static images. Converts static images into dynamic videos with customizable motion effects.",
    args_schema=GenerateVideoByFreepikInputSchema,
)
async def generate_video_by_freepik(
    prompt: str,
    input_images: list[str],
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    motion_strength: str = "medium",
    aspect_ratio: str = "16:9",
    duration: int = 5,
) -> str:
    """
    Generate a video using Freepik API by animating a static image
    """
    print(f'🛠️ Freepik Video Generation tool_call_id: {tool_call_id}')
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    print(f'🛠️ canvas_id {canvas_id} session_id {session_id}')

    # Inject the tool call id into the context
    ctx['tool_call_id'] = tool_call_id

    try:
        # Validate input_images is provided and not empty
        if not input_images or len(input_images) == 0:
            raise ValueError(
                "input_images is required and cannot be empty. Please provide at least one image to animate."
            )

        # Send start notification
        await send_video_start_notification(
            session_id, f"Starting Freepik video generation..."
        )

        # Process input images (use first image as input for animation)
        first_image = input_images[0]
        processed_image = await process_input_image(first_image)
        if not processed_image:
            raise ValueError(
                f"Failed to process input image: {first_image}. Please check if the image exists and is valid."
            )

        print(
            f"Using first input image for Freepik video generation: {first_image}"
        )

        # Create Freepik service and generate video
        freepik_service = FreepikService()
        result = await freepik_service.generate_video(
            prompt=prompt,
            input_image=processed_image,
            motion_strength=motion_strength,
            aspect_ratio=aspect_ratio,
            duration=duration,
        )

        video_url = result.get('result_url')
        if not video_url:
            raise Exception("No video URL returned from Freepik generation")

        # Process video result (save, update canvas, notify)
        return await process_video_result(
            video_url=video_url,
            session_id=session_id,
            canvas_id=canvas_id,
            provider_name="freepik",
        )

    except Exception as e:
        print(f"Error in Freepik video generation: {e}")
        raise e


# Export the tool for easy import
__all__ = ["generate_video_by_freepik"]
