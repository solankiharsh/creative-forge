"""
Image generation core module
Contains the main orchestration logic for image generation across different providers
"""

from typing import Optional, Dict, Any
from common import DEFAULT_PORT
from tools.utils.image_utils import process_input_image
from ..image_providers.image_base_provider import ImageProviderBase

from ..image_providers.creative_forge_provider import CreativeForgeImageProvider
from ..image_providers.openai_provider import OpenAIImageProvider
from ..image_providers.google_provider import GoogleImageProvider
from ..image_providers.freepik_provider import FreepikImageProvider
from ..image_providers.gemini_provider import GeminiImageProvider

# from ..image_providers.comfyui_provider import ComfyUIProvider
from services.canvas_saving_service import save_image_to_canvas
from .image_canvas_utils import extract_frame_metadata
import time

IMAGE_PROVIDERS: dict[str, ImageProviderBase] = {
    "creativeforge": CreativeForgeImageProvider(),
    "openai": OpenAIImageProvider(),
    "google": GoogleImageProvider(),
    "freepik": FreepikImageProvider(),
    "gemini": GeminiImageProvider(),
}


async def generate_image_with_provider(
    canvas_id: str,
    session_id: str,
    provider: str,
    model: str,
    # image generator args
    prompt: str,
    aspect_ratio: str = "1:1",
    input_images: Optional[list[str]] = None,
) -> str:
    """
    Generic image generation function, supports different models and providers

    Args:
        prompt: Image generation prompt
        aspect_ratio: Image aspect ratio
        model_name: Internal model name (e.g. 'gpt-image-1', 'imagen-4')
        model: Model identifier (e.g. 'openai/gpt-image-1', 'google/imagen-4')
        tool_call_id: Tool call ID
        config: Context run configuration, containing canvas_id, session_id, model_info, injected by langgraph
        input_images: Optional input reference image list

    Returns:
        str: Generation result message
    """

    provider_instance = IMAGE_PROVIDERS.get(provider)
    if not provider_instance:
        raise ValueError(f"Unknown provider: {provider}")

    # Process input images for the provider
    processed_input_images: list[str] | None = None
    if input_images:
        processed_input_images = []
        for image_path in input_images:
            processed_image = await process_input_image(image_path)
            if processed_image:
                processed_input_images.append(processed_image)

        print(f"Using {len(processed_input_images)} input images for generation")

    # Extract frame metadata if present
    frame_metadata = extract_frame_metadata(prompt)
    if frame_metadata:
        print(f"🖼️ Frame generation detected: {frame_metadata}")
    
    # Check if this is template generation by checking canvas metadata
    from services.db_service import db_service
    canvas_metadata = await db_service.get_canvas_metadata(canvas_id)
    is_template = bool(canvas_metadata.get('template_metadata')) if canvas_metadata else False
    
    # Prepare metadata with all generation parameters
    metadata: Dict[str, Any] = {
        "prompt": prompt,
        "model": model,
        "provider": provider,
        "aspect_ratio": aspect_ratio,
        "input_images": input_images or [],
        "is_template": is_template,  # NEW: Flag for template-specific API key usage
        "template_metadata": canvas_metadata.get('template_metadata') if canvas_metadata else None,
    }

    # Generate image using the selected provider with orchestration
    from services.image_orchestration_service import image_orchestration_service
    
    # Set the websocket service for real-time updates
    from services.websocket_service import send_to_websocket
    image_orchestration_service.set_websocket_service(send_to_websocket)
    
    mime_type, width, height, filename = await image_orchestration_service.generate_image_with_orchestration(
        provider_func=provider_instance.generate,
        session_id=session_id,
        canvas_id=canvas_id,
        prompt=prompt,
        model=model,
        aspect_ratio=aspect_ratio,
        input_images=processed_input_images,
        metadata=metadata,
    )

    # Save image to canvas with frame metadata
    image_url = await save_image_to_canvas(
        session_id, canvas_id, filename, mime_type, width, height, frame_metadata
    )

    # ✅ FIX: Use relative URL instead of hardcoded localhost (works in both dev and production)
    # If image_url is already a full URL (Supabase Storage), use it as-is
    if image_url.startswith('http'):
        final_url = image_url
    else:
        # It's a relative path like /api/file/abc.png - use as-is (relative URLs work everywhere)
        final_url = image_url
    
    return f"image generated successfully ![image_id: {filename}]({final_url})"
