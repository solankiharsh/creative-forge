"""
Video generation core module
Contains the main orchestration logic for video generation across different providers
"""

import traceback
from typing import List, cast, Optional, Any
from models.config_model import ModelInfo
from ..video_providers.video_base_provider import (
    get_default_provider,
    VideoProviderBase,
)

# Import all providers to ensure automatic registration (don't delete these imports)
from ..video_providers.sora_provider import SoraVideoProvider  # type: ignore
from ..video_providers.freepik_provider import FreepikVideoProvider  # type: ignore
from ..video_providers.replicate_provider import ReplicateVideoProvider  # type: ignore
from .video_canvas_utils import (
    send_video_start_notification,
    send_video_error_notification,
    process_video_result,
)
from tools.utils.image_canvas_utils import extract_frame_metadata


async def generate_video_with_provider(
    prompt: str,
    resolution: str,
    duration: int,
    aspect_ratio: str,
    model: str,
    tool_call_id: str,
    config: Any,
    input_images: Optional[list[str]] = None,
    camera_fixed: bool = True,
    **kwargs: Any,
) -> str:
    """
    Universal video generation function supporting different models and providers

    Args:
        prompt: Video generation prompt
        resolution: Video resolution (480p, 1080p)
        duration: Video duration in seconds (5, 10)
        aspect_ratio: Video aspect ratio (1:1, 16:9, 4:3, 21:9)
        model: Model identifier (e.g., 'doubao-seedance-1-0-pro')
        tool_call_id: Tool call ID
        config: Context runtime configuration containing canvas_id, session_id, model_info, injected by langgraph
        input_images: Optional input reference images list
        camera_fixed: Whether to keep camera fixed

    Returns:
        str: Generation result message
    """
    model_name = model.split(
        # Some model names contain "/", like "openai/gpt-image-1", need to handle
        '/'
    )[-1]
    print(f'🛠️ Video Generation {model_name} tool_call_id', tool_call_id)
    ctx = config.get('configurable', {})
    canvas_id = ctx.get('canvas_id', '')
    session_id = ctx.get('session_id', '')
    print(f'🛠️ canvas_id {canvas_id} session_id {session_id}')

    # Inject the tool call id into the context
    ctx['tool_call_id'] = tool_call_id

    # Extract frame metadata if present
    frame_metadata = extract_frame_metadata(prompt)
    if frame_metadata:
        print(f"🎥 Frame generation detected: {frame_metadata}")

    try:
        # Determine provider selection
        model_info_list: List[ModelInfo] = cast(
            List[ModelInfo], ctx.get('model_info', {}).get(model_name, [])
        )

        if model_info_list == []:
            # video registed as tool
            model_info_list: List[ModelInfo] = cast(
                List[ModelInfo], ctx.get('tool_list', {})
            )

        # Smart provider detection based on model name
        # This ensures Freepik models use Freepik provider, Sora uses OpenAI, etc.
        # Check for Replicate model path format (contains "/") first
        if '/' in model and ('minimax' in model.lower() or 'veo' in model.lower() or 'google/' in model.lower() or 'seedance' in model.lower() or 'omni-human' in model.lower()):
            provider_name = 'replicate'
            print(f"🎥 Detected Replicate model from model path: {model}")
        elif 'freepik' in model.lower() or 'kling' in model.lower() or 'hailuo' in model.lower():
            provider_name = 'freepik'
            print(f"🎥 Detected Freepik model from model name: {model}")
        elif 'sora' in model.lower():
            provider_name = 'openai'
            print(f"🎥 Detected Sora model from model name: {model}")
        else:
            # Use get_default_provider for other models
            provider_name = get_default_provider(model_info_list)
            print(f"🎥 Using default provider selection: {provider_name} for {model_name}")

        print(f"🎥 Final provider: {provider_name} for {model_name}")

        # Create provider instance
        provider_instance = VideoProviderBase.create_provider(provider_name)

        # Send start notification
        await send_video_start_notification(
            session_id,
            f"Starting video generation using {model_name} via {provider_name}...",
        )

        # Process input images for the provider
        processed_input_images = None
        if input_images:
            # For some providers, we might need to process input images differently
            # For now, just pass them as is
            processed_input_images = input_images

        # Generate video using the selected provider
        video_url = await provider_instance.generate(
            prompt=prompt,
            model=model,
            resolution=resolution,
            duration=duration,
            aspect_ratio=aspect_ratio,
            input_images=processed_input_images,
            camera_fixed=camera_fixed,
            session_id=session_id,
            tool_call_id=tool_call_id,
            **kwargs,
        )

        # Process video result (save, update canvas, notify)
        # Note: provider_name removed - not supported by process_video_result signature
        print(f"🎥 Video generation completed using {model_name} ({provider_name})")
        return await process_video_result(
            session_id=session_id,
            canvas_id=canvas_id,
            video_url=video_url,
            frame_metadata=frame_metadata,
        )

    except Exception as e:
        error_message = str(e)
        print(f"🎥 Error generating video with {model_name}: {error_message}")
        traceback.print_exc()

        # Send error notification
        await send_video_error_notification(session_id, error_message)

        # Re-raise the exception for proper error handling
        raise Exception(f"{model_name} video generation failed: {error_message}")
