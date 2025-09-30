from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig
from services.google_service import GoogleService


class GenerateVideoByVeo3GoogleInputSchema(BaseModel):
    prompt: str = Field(description="Required. The prompt for video generation. Describe what you want to see in the video.")
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool("generate_video_by_veo3_google", description="Generate high-quality videos using Google's Veo3 model. Advanced text-to-video generation with excellent quality and realistic motion.", args_schema=GenerateVideoByVeo3GoogleInputSchema)
async def generate_video_by_veo3_google(
    prompt: str,
    tool_call_id: str,
    config: RunnableConfig,
) -> str:
    """
    Generate video using Google's Veo3 model
    
    Args:
        prompt: Text prompt for video generation
        tool_call_id: Tool call ID for tracking
        config: Runnable configuration
        
    Returns:
        Result message with video URL
    """
    try:
        # Get session info from config
        session_id = config.get("configurable", {}).get("session_id", "default")
        
        print(f"🎬 Starting Google Veo3 video generation for session: {session_id}")
        print(f"📝 Prompt: {prompt}")
        
        # Initialize Google service
        google_service = GoogleService()
        
        # Generate video
        result = await google_service.generate_video(prompt)
        
        video_url = result["result_url"]
        result_message = f"✅ Google Veo3 video generated successfully!\n\n🎬 Video URL: {video_url}\n\n📝 Prompt used: {prompt}"
        
        print(f"✅ Google Veo3 video generation completed: {video_url}")
        return result_message
        
    except Exception as e:
        error_message = f"❌ Error generating video with Google Veo3: {str(e)}"
        print(error_message)
        return error_message
