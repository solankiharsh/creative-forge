"""
Image generation core module
Contains the main orchestration logic for image generation across different providers
"""

from typing import Optional, Dict, Any, List
from common import DEFAULT_PORT
from tools.utils.image_utils import process_input_image
from ..image_providers.image_base_provider import ImageProviderBase

from ..image_providers.openai_provider import OpenAIImageProvider
from ..image_providers.google_provider import GoogleImageProvider
from ..image_providers.freepik_provider import FreepikImageProvider
from ..image_providers.replicate_provider import ReplicateImageProvider

# from ..image_providers.comfyui_provider import ComfyUIProvider
from services.canvas_saving_service import save_image_to_canvas
from .image_canvas_utils import extract_frame_metadata
from utils.logger_config import logger
import time

IMAGE_PROVIDERS: dict[str, ImageProviderBase] = {
    "openai": OpenAIImageProvider(),
    "google": GoogleImageProvider(),
    "freepik": FreepikImageProvider(),
    "replicate": ReplicateImageProvider(),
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
    return_image_url: bool = False,
    **kwargs: Any,
) -> str | tuple[str, str]:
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
        
        if processed_input_images:
            logger.info(f"Using {len(processed_input_images)} input images for generation")

    # Extract frame metadata if present
    frame_metadata = extract_frame_metadata(prompt)
    if frame_metadata:
        logger.info(f"🖼️ Frame generation detected: {frame_metadata}")
    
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
        "session_id": session_id,  # Add session_id for progress updates
    }

    # Generate image using the selected provider with orchestration
    from services.image_orchestration_service import image_orchestration_service
    
    # Set the websocket service for real-time updates
    from services.websocket_service import send_to_websocket
    image_orchestration_service.set_websocket_service(send_to_websocket)
    
    try:
        result = await image_orchestration_service.generate_image_with_orchestration(
            provider_func=provider_instance.generate,
            session_id=session_id,
            canvas_id=canvas_id,
            prompt=prompt,
            model=model,
            aspect_ratio=aspect_ratio,
            input_images=processed_input_images,
            metadata=metadata,
            **kwargs,  # Pass through model-specific parameters
        )
        # Handle both old format (4 values) and new format (5 values with URL)
        if len(result) == 5:
            mime_type, width, height, filename, image_url_from_orchestration = result
        else:
            mime_type, width, height, filename = result
            image_url_from_orchestration = None
    except Exception as e:
        # Ensure error is sent to frontend to prevent stuck "thinking" state
        error_msg = str(e)
        logger.error(f"❌ Image generation failed: {error_msg}")
        await send_to_websocket(session_id, {
            'type': 'error',
            'message': f'Image generation failed: {error_msg[:200]}',
            'canvas_id': canvas_id,
        })
        raise  # Re-raise to let caller handle it

    # Save image to canvas (simple like jaaz)
    logger.info(f"💾 Saving image to canvas: {filename}")
    
    # ✅ FIX: Always use Supabase URL, reject CDN URLs
    from services.storage_service import storage_service
    from utils.url_utils import validate_and_force_supabase_url
    
    image_url = image_url_from_orchestration
    if not image_url:
        # Try to get Supabase URL, but verify file actually exists
        try:
            # Check if file exists in Supabase before getting URL
            file_exists = await storage_service.file_exists(f"canvases/{filename}")
            if file_exists:
                image_url = await storage_service.get_public_url(f"canvases/{filename}")
                logger.info(f"✅ File exists in Supabase, using URL: {image_url[:100]}...")
            else:
                logger.warning(f"⚠️ File not in Supabase Storage, using local fallback")
                image_url = f"/api/file/{filename}"
        except Exception as e:
            logger.warning(f"⚠️ Could not check/get Supabase URL: {e}")
            image_url = f"/api/file/{filename}"
    
    # Ensure image_url is a string
    if not isinstance(image_url, str):
        image_url = f"/api/file/{filename}"
    
    # ✅ CRITICAL: Only validate Supabase URL if file actually exists
    # Don't construct Supabase URLs for files that don't exist
    if image_url.startswith("http") and "supabase" in image_url:
        # Verify file actually exists in Supabase before using the URL
        try:
            file_exists = await storage_service.file_exists(f"canvases/{filename}")
            if file_exists:
                # File exists, URL is valid - use it
                logger.info(f"✅ Verified Supabase URL is valid: {image_url[:100]}...")
            else:
                # File doesn't exist in Supabase, use local fallback
                logger.warning(f"⚠️ Supabase URL provided but file doesn't exist, using local fallback: {filename}")
                image_url = f"/api/file/{filename}"
        except Exception as e:
            logger.warning(f"⚠️ Could not verify Supabase URL, using local fallback: {e}")
            image_url = f"/api/file/{filename}"
    elif image_url.startswith("/api/file"):
        # Local URL - use as-is
        logger.info(f"✅ Using local file URL: {image_url}")
    else:
        # Unknown URL format - check if file exists locally, otherwise use local fallback
        from services.config_service import FILES_DIR
        import os
        local_file_path = os.path.join(FILES_DIR, filename)
        if os.path.exists(local_file_path):
            logger.info(f"✅ File exists locally, using local URL: /api/file/{filename}")
            image_url = f"/api/file/{filename}"
        else:
            logger.warning(f"⚠️ Unknown URL format and file not found locally, using local fallback: {image_url[:100]}")
            image_url = f"/api/file/{filename}"
    
    # Save to canvas
    saved_url = await save_image_to_canvas(
        session_id, canvas_id, filename, mime_type, width, height, frame_metadata, image_url=image_url
    )
    
    # Use the saved URL
    image_url = saved_url if saved_url else image_url
    
    # Return result message (simple like jaaz)
    result_message = f"Image generated successfully. ![image_id: {filename}]({image_url})"
    logger.info(f"✅ Image generation complete, returning result")
    if return_image_url:
        return result_message, image_url
    return result_message
