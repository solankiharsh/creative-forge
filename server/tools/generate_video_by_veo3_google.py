from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig
from services.google_service import GoogleService
from tools.video_generation.video_canvas_utils import send_video_start_notification, process_video_result


class GenerateVideoByVeo3GoogleInputSchema(BaseModel):
    prompt: str = Field(description="Required. The prompt for video generation. Describe what you want to see in the video.")
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool("generate_video_by_veo3_google", description="Generate high-quality videos using Google's Veo3 model. Fast text-to-video generation with excellent quality.", args_schema=GenerateVideoByVeo3GoogleInputSchema)
async def generate_video_by_veo3_google(
    prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> str:
    """
    Generate a video using Google's Veo3 model
    """
    print(f'🛠️ Google Veo3 Video Generation tool_call_id: {tool_call_id}')
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    print(f'🛠️ canvas_id {canvas_id} session_id {session_id}')

    ctx['tool_call_id'] = tool_call_id

    try:
        await send_video_start_notification(session_id, f"Starting Google Veo3 video generation...")

        google_service = GoogleService()
        result = await google_service.generate_video(
            prompt=prompt,
            model="veo-3.0-generate-preview",
        )

        video_url = result.get('result_url')
        if not video_url:
            raise Exception("No video URL returned from Google Veo3 generation")

        return await process_video_result(
            video_url=video_url,
            session_id=session_id,
            canvas_id=canvas_id,
            provider_name="google_veo3",
        )

    except Exception as e:
        print(f"Error in Google Veo3 video generation: {e}")
        raise e


__all__ = ["generate_video_by_veo3_google"]
