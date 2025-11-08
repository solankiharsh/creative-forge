"""
Image generation core module
Contains the main orchestration logic for image generation across different providers
"""

from typing import Optional, Dict, Any, List
from common import DEFAULT_PORT
from tools.utils.image_utils import process_input_image
from ..image_providers.image_base_provider import ImageProviderBase

from ..image_providers.creative_forge_provider import CreativeForgeImageProvider
from ..image_providers.openai_provider import OpenAIImageProvider
from ..image_providers.google_provider import GoogleImageProvider
from ..image_providers.freepik_provider import FreepikImageProvider
from ..image_providers.gemini_provider import GeminiImageProvider
from ..image_providers.replicate_provider import ReplicateImageProvider

# from ..image_providers.comfyui_provider import ComfyUIProvider
from services.canvas_saving_service import save_image_to_canvas
from .image_canvas_utils import extract_frame_metadata
from utils.logger_config import logger
import time

IMAGE_PROVIDERS: dict[str, ImageProviderBase] = {
    "creativeforge": CreativeForgeImageProvider(),
    "openai": OpenAIImageProvider(),
    "google": GoogleImageProvider(),
    "freepik": FreepikImageProvider(),
    "gemini": GeminiImageProvider(),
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
    is_editing_request = False
    placeholder_element_id: Optional[str] = None
    
    if input_images:
        # Filter out corrupted/invalid file_ids (from incomplete streaming JSON)
        # Common corruption patterns: contains '?', too short, invalid characters
        original_count = len(input_images)
        valid_input_images = []
        for img in input_images:
            if isinstance(img, str):
                # Filter out corrupted file_ids
                # Valid file_ids: start with 'im_', contain alphanumeric/underscore/dash, end with .png/.jpg/etc or no extension
                is_corrupted = (
                    len(img) < 3 or  # Too short
                    img == '?' or  # Single question mark
                    '?' in img or  # Contains question marks (streaming artifact)
                    (not img.startswith('im_') and not img.startswith('http') and not img.startswith('data:') and len(img) < 5)  # Invalid format
                )
                
                if is_corrupted:
                    logger.warning(f"⚠️ Filtered out corrupted file_id from streaming: '{img}'")
                    print(f"  ⚠️ Filtered corrupted file_id: {img}")
                else:
                    valid_input_images.append(img)
            else:
                valid_input_images.append(img)
        
        # Only proceed if we have valid input images
        if not valid_input_images:
            logger.warning(f"⚠️ All input images were corrupted/invalid. Original: {input_images}")
            input_images = None  # Treat as no input images
        else:
            input_images = valid_input_images
            if len(valid_input_images) < original_count:
                logger.info(f"✅ Filtered {original_count - len(valid_input_images)} corrupted file_id(s), using {len(valid_input_images)} valid one(s)")
        
        if input_images:
            is_editing_request = True
            print("=" * 80)
            print("✏️ EDITING REQUEST DETECTED - DEBUG INFO")
            print("=" * 80)
            print(f"Input images received: {input_images}")
            print(f"Input images type: {type(input_images)}")
            print(f"Number of images: {len(input_images)}")
            for i, img in enumerate(input_images):
                print(f"  [{i+1}] {img[:100] if isinstance(img, str) else img}")
            logger.info(f"✏️ Editing request detected with {len(input_images)} input image(s)")
        
        # For editing requests, try to find the original image element on canvas
        # and create a placeholder, and convert file_ids to URLs
        canvas_data = None
        elements = []
        files = {}
        try:
            from services.db_service import db_service
            print(f"📊 Loading canvas data for canvas_id: {canvas_id}")
            canvas = await db_service.get_canvas_data(canvas_id)
            if canvas:
                canvas_data = canvas.get('data', {})
                elements = canvas_data.get('elements', [])
                files = canvas_data.get('files', {})
                print(f"✅ Canvas loaded: {len(elements)} elements, {len(files)} files")
                print(f"📁 Available file_ids (first 10): {list(files.keys())[:10]}")
                
                # Try to find the original element by file_id and create placeholder
                for image_path in input_images:
                    # Extract file_id from path (could be filename or URL)
                    file_id = image_path.split('/')[-1].split('.')[0] if '/' in image_path else image_path.split('.')[0]
                    
                    # Find element with matching fileId
                    for element in elements:
                        if element.get('fileId') == file_id or element.get('fileId', '').startswith(file_id):
                            # Found original element - create placeholder
                            from services.canvas_placeholder_service import create_editing_placeholder
                            placeholder_element_id = await create_editing_placeholder(
                                session_id=session_id,
                                canvas_id=canvas_id,
                                original_element_id=element.get('id'),
                                original_file_id=element.get('fileId'),
                                width=int(element.get('width', 1024)),
                                height=int(element.get('height', 1024)),
                                x=float(element.get('x', 0)),
                                y=float(element.get('y', 0)),
                            )
                            logger.info(f"✅ Created placeholder {placeholder_element_id} for editing")
                            break
                    
                    if placeholder_element_id:
                        break
            else:
                print(f"⚠️ Canvas not found for canvas_id: {canvas_id}")
        except Exception as e:
            logger.warning(f"⚠️ Failed to create placeholder: {e}")
            # Continue without placeholder
        
        # Convert file_ids to local file paths (like jaaz does)
        processed_input_images = []
        failed_images = []
        print(f"\n🔄 CONVERTING FILE_IDS TO LOCAL FILES (jaaz-style):")
        print("-" * 80)
        for idx, image_path in enumerate(input_images):
            print(f"\n[{idx+1}] Processing: {image_path}")
            local_file_path = None
            
            # If it's not already a URL or data URL, try to look it up in canvas files and download
            is_url = (isinstance(image_path, str) and 
                     (image_path.startswith('http://') or 
                      image_path.startswith('https://') or 
                      image_path.startswith('data:image/')))
            
            if not is_url:
                print(f"  → Detected as file_id (not URL/data URL)")
                # Extract file_id - try both with and without extension
                file_id_with_ext = image_path.split('/')[-1] if '/' in image_path else image_path
                file_id_no_ext = file_id_with_ext.split('.')[0]
                print(f"  → file_id_with_ext: {file_id_with_ext}")
                print(f"  → file_id_no_ext: {file_id_no_ext}")
                
                # Look up in canvas files and download to local storage
                matched_file_id = None
                image_url = None
                
                if files and file_id_with_ext in files:
                    matched_file_id = file_id_with_ext
                    file_data = files.get(file_id_with_ext, {})
                    image_url = file_data.get('dataURL', image_path)
                    print(f"  ✅ EXACT MATCH (with ext): Found in canvas files")
                elif files and file_id_no_ext in files:
                    matched_file_id = file_id_no_ext
                    file_data = files.get(file_id_no_ext, {})
                    image_url = file_data.get('dataURL', image_path)
                    print(f"  ✅ EXACT MATCH (no ext): Found in canvas files")
                elif files:
                    # Try to find by partial match
                    print(f"  → Trying partial match...")
                    for fid, fdata in files.items():
                        if (fid == file_id_with_ext or fid == file_id_no_ext or 
                            fid.startswith(file_id_no_ext) or file_id_no_ext in fid):
                            matched_file_id = fid
                            image_url = fdata.get('dataURL', image_path)
                            print(f"  ✅ PARTIAL MATCH: Matched '{fid}'")
                            break
                
                if matched_file_id and image_url:
                    # Convert relative URLs to full URLs for downloading
                    if image_url.startswith('/api/file/'):
                        from services.storage_service import storage_service
                        try:
                            # Try to get Supabase URL first
                            image_url = storage_service.get_public_url(f"canvases/{matched_file_id}")
                            print(f"  → Converted relative URL to Supabase URL")
                        except:
                            # Fallback to local backend URL
                            import os
                            port = os.getenv('BACKEND_PORT', '57988')
                            image_url = f"http://localhost:{port}{image_url}"
                            print(f"  → Converted relative URL to local backend URL")
                    
                    # Download image to local storage (like jaaz does)
                    try:
                        import aiohttp
                        import os
                        from services.config_service import FILES_DIR
                        
                        print(f"  → Downloading from URL: {image_url[:100]}...")
                        async with aiohttp.ClientSession() as session:
                            async with session.get(image_url) as response:
                                if response.status == 200:
                                    image_data = await response.read()
                                    
                                    # Save to local file with the same name as file_id
                                    local_file_path = os.path.join(FILES_DIR, file_id_with_ext)
                                    os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
                                    
                                    with open(local_file_path, 'wb') as f:
                                        f.write(image_data)
                                    
                                    print(f"  ✅ Downloaded and saved to local: {local_file_path}")
                                    logger.info(f"📁 Downloaded file_id {file_id_with_ext} to local: {local_file_path}")
                                else:
                                    raise Exception(f"Failed to download: HTTP {response.status}")
                    except Exception as e:
                        logger.error(f"❌ Failed to download image: {e}")
                        failed_images.append(image_path)
                        continue
                else:
                    print(f"  ❌ NO MATCH FOUND in canvas files")
                    print(f"  ⚠️ Available file_ids: {list(files.keys())[:10]}")
                    
                    # Try to find file in local storage or construct URL from storage_service
                    try:
                        from services.storage_service import storage_service
                        from services.config_service import FILES_DIR
                        import os
                        
                        # Check if file exists locally
                        local_file_path = os.path.join(FILES_DIR, file_id_with_ext)
                        if os.path.exists(local_file_path):
                            print(f"  ✅ Found file in local storage: {local_file_path}")
                            matched_file_id = file_id_with_ext
                            local_file_path = local_file_path
                        else:
                            # Try without extension
                            local_file_path_no_ext = os.path.join(FILES_DIR, file_id_no_ext)
                            if os.path.exists(local_file_path_no_ext):
                                print(f"  ✅ Found file in local storage (no ext): {local_file_path_no_ext}")
                                matched_file_id = file_id_no_ext
                                local_file_path = local_file_path_no_ext
                            else:
                                # Try to construct Supabase URL
                                try:
                                    image_url = storage_service.get_public_url(f"canvases/{file_id_with_ext}")
                                    print(f"  ✅ Constructed Supabase URL: {image_url[:100]}...")
                                    matched_file_id = file_id_with_ext
                                    # Will download from URL below
                                except:
                                    # Last resort: try with no extension
                                    try:
                                        image_url = storage_service.get_public_url(f"canvases/{file_id_no_ext}")
                                        print(f"  ✅ Constructed Supabase URL (no ext): {image_url[:100]}...")
                                        matched_file_id = file_id_no_ext
                                    except Exception as e:
                                        logger.warning(f"⚠️ Could not find file_id {file_id_with_ext} or {file_id_no_ext} in canvas files, local storage, or Supabase. Available file_ids: {list(files.keys())[:5]}... Error: {e}")
                                        failed_images.append(image_path)
                                        continue
                        
                        # If we found a local file, use it directly
                        if matched_file_id and 'local_file_path' in locals() and os.path.exists(local_file_path):
                            print(f"  → Using local file: {local_file_path}")
                            processed_image = await process_input_image(local_file_path, canvas_id, session_id)
                            if processed_image:
                                processed_input_images.append(processed_image)
                                continue
                    except Exception as e:
                        logger.warning(f"⚠️ Failed to check local storage or construct URL: {e}")
                    
                    logger.warning(f"⚠️ Could not find file_id {file_id_with_ext} or {file_id_no_ext} in canvas files. Available file_ids: {list(files.keys())[:5]}...")
                    failed_images.append(image_path)
                    continue
            else:
                print(f"  → Already a URL/data URL, will process directly")
                local_file_path = None  # Will be processed as URL/data URL
            
            # Process the image (local file path or URL/data URL)
            if local_file_path:
                # Use local file path (like jaaz)
                print(f"  → Processing local file: {local_file_path}")
                processed_image = await process_input_image(local_file_path, canvas_id, session_id)
            else:
                # Process URL or data URL directly
                print(f"  → Processing URL/data URL: {image_path[:100]}...")
                processed_image = await process_input_image(image_path, canvas_id, session_id)
            
            if processed_image:
                print(f"  ✅ Successfully processed (base64 length: {len(processed_image) if processed_image else 0})")
                processed_input_images.append(processed_image)
            else:
                print(f"  ❌ Failed to process image")
                failed_images.append(image_path)
        
        print("-" * 80)
        print(f"📊 Conversion Summary: {len(processed_input_images)} succeeded, {len(failed_images)} failed")
        print("=" * 80)
        
        # If we expected input images but couldn't process any, fail early
        if len(processed_input_images) == 0 and len(input_images) > 0:
            error_msg = (
                f"Failed to process input image(s). "
                f"Could not load: {', '.join(failed_images[:3])}"
                f"{'...' if len(failed_images) > 3 else ''}. "
                f"Please ensure the image URLs are accessible or the file paths are correct."
            )
            logger.error(f"❌ {error_msg}")
            # Send error to frontend immediately (both progress and error events)
            from services.websocket_service import send_to_websocket
            try:
                # Send as image_generation_progress for UI updates
                await send_to_websocket(session_id, {
                    'type': 'image_generation_progress',
                    'data': {
                        'status': 'error',
                        'error': error_msg,
                        'progress': 0
                    }
                })
                # Also send as error event for error handler
                await send_to_websocket(session_id, {
                    'type': 'error',
                    'error': error_msg
                })
            except Exception as e:
                logger.warning(f"⚠️ Failed to send error to frontend: {e}")
            raise ValueError(error_msg)
        
        if failed_images:
            logger.warning(f"⚠️ Failed to process {len(failed_images)} input image(s), using {len(processed_input_images)} successfully processed image(s)")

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
        "session_id": session_id,  # Add session_id for progress updates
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
    logger.info(f"💾 Saving image to canvas: {filename}")
    try:
        # If this is an editing request and we have a placeholder, update it instead of creating new element
        if is_editing_request and placeholder_element_id:
            from services.canvas_placeholder_service import update_placeholder_with_image
            from services.storage_service import storage_service
            try:
                image_url = storage_service.get_public_url(f"canvases/{filename}")
            except:
                image_url = f"/api/file/{filename}"
            
            await update_placeholder_with_image(
                session_id=session_id,
                canvas_id=canvas_id,
                placeholder_element_id=placeholder_element_id,
                new_file_id=filename,
                new_file_url=image_url,
                mime_type=mime_type,
            )
            logger.info(f"✅ Placeholder updated with image, URL: {image_url[:100]}...")
        elif is_editing_request:
            # Editing request but no placeholder was created (placeholder creation failed)
            # Still save as new image on canvas so it appears
            logger.warning(f"⚠️ Editing request but no placeholder found, saving as new image")
            image_url = await save_image_to_canvas(
                session_id, canvas_id, filename, mime_type, width, height, frame_metadata
            )
            logger.info(f"✅ Edited image saved to canvas as new element, URL: {image_url[:100]}...")
        else:
            # Normal save (new image, not editing)
            image_url = await save_image_to_canvas(
                session_id, canvas_id, filename, mime_type, width, height, frame_metadata
            )
            logger.info(f"✅ Image saved to canvas, URL: {image_url[:100]}...")
    except Exception as e:
        logger.error(f"❌ Failed to save image to canvas: {e}")
        logger.exception("Full traceback for canvas save error:")
        # Still return success message even if canvas save fails (image was generated)
        image_url = f"/api/file/{filename}"

    # ✅ FIX: Use relative URL instead of hardcoded localhost (works in both dev and production)
    # If image_url is already a full URL (Supabase Storage), use it as-is
    if image_url.startswith('http'):
        final_url = image_url
    else:
        # It's a relative path like /api/file/abc.png - use as-is (relative URLs work everywhere)
        final_url = image_url
    
    result_message = f"image generated successfully ![image_id: {filename}]({final_url})"
    logger.info(f"✅ Image generation complete, returning result: {result_message[:100]}...")
    return result_message
