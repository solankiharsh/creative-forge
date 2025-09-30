from typing import Annotated
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.runnables import RunnableConfig
from services.google_service import GoogleService
from tools.utils.image_canvas_utils import send_image_start_notification, process_image_result


class GenerateImageByNanoBananaGoogleInputSchema(BaseModel):
    prompt: str = Field(description="Required. The prompt for image generation. Describe what you want to see in the image.")
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool("generate_image_by_nano_banana_google", description="Generate high-quality images using Google's Nano Banana model (gemini-2.5-flash-image-preview). Fast text-to-image generation with excellent quality.", args_schema=GenerateImageByNanoBananaGoogleInputSchema)
async def generate_image_by_nano_banana_google(
    prompt: str,
    tool_call_id: str,
    config: RunnableConfig,
) -> str:
    """
    Generate image using Google's Nano Banana model
    
    Args:
        prompt: Text prompt for image generation
        tool_call_id: Tool call ID for tracking
        config: Runnable configuration
        
    Returns:
        Result message with image URL
    """
    try:
        # Get session and canvas info from config
        session_id = config.get("configurable", {}).get("session_id", "default")
        canvas_id = config.get("configurable", {}).get("canvas_id", "default")
        
        # Send start notification
        await send_image_start_notification(session_id, "Google Nano Banana", prompt)
        
        # Initialize Google service
        google_service = GoogleService()
        
        # Generate image
        result = await google_service.generate_image(prompt)
        
        # Process result and save to canvas
        result_message = await process_image_result(
            image_url=result["result_url"],
            session_id=session_id,
            canvas_id=canvas_id,
            provider_name="google_nano_banana"
        )
        
        return result_message
        
    except Exception as e:
        error_message = f"Error generating image with Google Nano Banana: {str(e)}"
        print(f"❌ {error_message}")
        return error_message
