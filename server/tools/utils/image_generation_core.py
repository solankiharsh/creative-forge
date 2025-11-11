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
from ..image_providers.gemini_provider import GeminiImageProvider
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
    is_new_image_placeholder = False  # Track if this is a new image placeholder (not editing)
    
    # Initialize files dict early to avoid NameError in all code paths
    canvas_data = None
    elements = []
    files = {}  # Initialize files dict to avoid NameError
    
    # Determine if this is actually an editing request or just reference images for style guidance
    # Some models (like Gemini 2.5 Flash) use reference_images for style guidance, NOT editing
    # Editing models: openai (GPT Image), etc.
    # Reference image models: gemini-2-5-flash, freepik-gemini-2-5-flash (use reference_images for style, not editing)
    is_reference_image_model = (
        'gemini' in model.lower() or 
        'freepik-gemini' in model.lower() or
        model.lower() in ['gemini-2.5-flash-image-preview', 'freepik-gemini-2-5-flash']
    )
    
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
        
        # Only treat as editing if NOT a reference image model
        # Reference image models use input_images for style guidance, not editing
        if input_images and not is_reference_image_model:
            is_editing_request = True
            logger.debug(f"✏️ Editing request detected - Input images: {input_images}, Type: {type(input_images)}, Count: {len(input_images)}")
            for i, img in enumerate(input_images):
                logger.debug(f"  [{i+1}] {img[:100] if isinstance(img, str) else img}")
            logger.info(f"✏️ Editing request detected with {len(input_images)} input image(s)")
        elif input_images and is_reference_image_model:
            logger.info(f"🎨 Reference image(s) provided for style guidance (not editing): {len(input_images)} image(s)")
        
        # For editing requests (not reference images), try to find the original image element on canvas
        # and create a placeholder, and convert file_ids to URLs
        if is_editing_request:
            try:
                from services.db_service import db_service
                logger.debug(f"📊 Loading canvas data for canvas_id: {canvas_id}")
                canvas = await db_service.get_canvas_data(canvas_id)
                if canvas:
                    canvas_data = canvas.get('data', {})
                    elements = canvas_data.get('elements', [])
                    files = canvas_data.get('files', {})
                    logger.debug(f"✅ Canvas loaded: {len(elements)} elements, {len(files)} files")
                    logger.debug(f"📁 Available file_ids (first 10): {list(files.keys())[:10]}")
                    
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
                    logger.warning(f"⚠️ Canvas not found for canvas_id: {canvas_id}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to create placeholder: {e}")
                # Continue without placeholder - files dict is already initialized
        
        # Convert file_ids to local file paths (like jaaz does)
        # Only do this for editing requests, not for reference images
        # For reference images, pass them through as-is (they're already URLs or base64)
        if is_editing_request:
            processed_input_images = []
            failed_images = []
            logger.debug("🔄 Converting file_ids to local files (jaaz-style)")
            for idx, image_path in enumerate(input_images):
                logger.debug(f"[{idx+1}] Processing: {image_path}")
                local_file_path = None
                
                # If it's not already a URL or data URL, try to look it up in canvas files and download
                is_url = (isinstance(image_path, str) and 
                         (image_path.startswith('http://') or 
                          image_path.startswith('https://') or 
                          image_path.startswith('data:image/')))
                
                if not is_url:
                    logger.debug(f"  → Detected as file_id (not URL/data URL)")
                    # Extract file_id - try both with and without extension
                    file_id_with_ext = image_path.split('/')[-1] if '/' in image_path else image_path
                    file_id_no_ext = file_id_with_ext.split('.')[0]
                    logger.debug(f"  → file_id_with_ext: {file_id_with_ext}")
                    logger.debug(f"  → file_id_no_ext: {file_id_no_ext}")
                    
                    # Look up in canvas files and download to local storage
                    matched_file_id = None
                    image_url = None
                    
                    if files and file_id_with_ext in files:
                        matched_file_id = file_id_with_ext
                        file_data = files.get(file_id_with_ext, {})
                        image_url = file_data.get('dataURL', image_path)
                        logger.debug(f"  ✅ EXACT MATCH (with ext): Found in canvas files")
                    elif files and file_id_no_ext in files:
                        matched_file_id = file_id_no_ext
                        file_data = files.get(file_id_no_ext, {})
                        image_url = file_data.get('dataURL', image_path)
                        logger.debug(f"  ✅ EXACT MATCH (no ext): Found in canvas files")
                    elif files:
                        # Try to find by partial match
                        logger.debug(f"  → Trying partial match...")
                        for fid, fdata in files.items():
                            if (fid == file_id_with_ext or fid == file_id_no_ext or 
                                fid.startswith(file_id_no_ext) or file_id_no_ext in fid):
                                matched_file_id = fid
                                image_url = fdata.get('dataURL', image_path)
                                logger.debug(f"  ✅ PARTIAL MATCH: Matched '{fid}'")
                                break
                    
                    if matched_file_id and image_url:
                        # Convert relative URLs to full URLs for downloading
                        if image_url.startswith('/api/file/'):
                            from services.storage_service import storage_service
                            try:
                                # Try to get Supabase URL first
                                image_url = await storage_service.get_public_url(f"canvases/{matched_file_id}")
                                logger.debug(f"  → Converted relative URL to Supabase URL")
                            except:
                                # Fallback to local backend URL
                                import os
                                port = os.getenv('BACKEND_PORT', '57988')
                                image_url = f"http://localhost:{port}{image_url}"
                                logger.debug(f"  → Converted relative URL to local backend URL")
                        
                        # Download image to local storage (like jaaz does)
                        try:
                            import aiohttp
                            import os
                            from services.config_service import FILES_DIR
                            
                            logger.debug(f"  → Downloading from URL: {image_url[:100]}...")
                            # Use SSL context that doesn't verify certificates (for Supabase SSL issues)
                            import ssl
                            ssl_context = ssl.create_default_context()
                            ssl_context.check_hostname = False
                            ssl_context.verify_mode = ssl.CERT_NONE
                            connector = aiohttp.TCPConnector(ssl=ssl_context)
                            
                            async with aiohttp.ClientSession(connector=connector) as session:
                                async with session.get(image_url, timeout=aiohttp.ClientTimeout(total=60.0)) as response:
                                    if response.status == 200:
                                        image_data = await response.read()
                                        
                                        # Save to local file with the same name as file_id
                                        local_file_path = os.path.join(FILES_DIR, file_id_with_ext)
                                        os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
                                        
                                        with open(local_file_path, 'wb') as f:
                                            f.write(image_data)
                                        
                                        logger.info(f"📁 Downloaded file_id {file_id_with_ext} to local: {local_file_path}")
                                    else:
                                        raise Exception(f"Failed to download: HTTP {response.status}")
                        except Exception as e:
                            logger.error(f"❌ Failed to download image: {e}")
                            failed_images.append(image_path)
                            continue
                    else:
                        logger.debug(f"  ❌ NO MATCH FOUND in canvas files")
                        logger.debug(f"  ⚠️ Available file_ids: {list(files.keys())[:10]}")
                        
                        # Try to find file in local storage or construct URL from storage_service
                        try:
                            from services.storage_service import storage_service
                            from services.config_service import FILES_DIR
                            import os
                            
                            # Check if file exists locally
                            local_file_path = os.path.join(FILES_DIR, file_id_with_ext)
                            if os.path.exists(local_file_path):
                                logger.debug(f"  ✅ Found file in local storage: {local_file_path}")
                                matched_file_id = file_id_with_ext
                                local_file_path = local_file_path
                            else:
                                # Try without extension
                                local_file_path_no_ext = os.path.join(FILES_DIR, file_id_no_ext)
                                if os.path.exists(local_file_path_no_ext):
                                    logger.debug(f"  ✅ Found file in local storage (no ext): {local_file_path_no_ext}")
                                    matched_file_id = file_id_no_ext
                                    local_file_path = local_file_path_no_ext
                                else:
                                    # Try to construct Supabase URL
                                    try:
                                        image_url = await storage_service.get_public_url(f"canvases/{file_id_with_ext}")
                                        logger.debug(f"  ✅ Constructed Supabase URL: {image_url[:100]}...")
                                        matched_file_id = file_id_with_ext
                                        # Will download from URL below
                                    except:
                                        # Last resort: try with no extension
                                        try:
                                            image_url = await storage_service.get_public_url(f"canvases/{file_id_no_ext}")
                                            logger.debug(f"  ✅ Constructed Supabase URL (no ext): {image_url[:100]}...")
                                            matched_file_id = file_id_no_ext
                                        except Exception as e:
                                            logger.warning(f"⚠️ Could not find file_id {file_id_with_ext} or {file_id_no_ext} in canvas files, local storage, or Supabase. Available file_ids: {list(files.keys())[:5]}... Error: {e}")
                                            failed_images.append(image_path)
                                            continue
                            
                            # If we found a local file, use it directly
                            if matched_file_id and 'local_file_path' in locals() and os.path.exists(local_file_path):
                                logger.debug(f"  → Using local file: {local_file_path}")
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
                    logger.debug(f"  → Already a URL/data URL, will process directly")
                    local_file_path = None  # Will be processed as URL/data URL
                
                # Process the image (local file path or URL/data URL)
                if local_file_path:
                    # Use local file path (like jaaz)
                    logger.debug(f"  → Processing local file: {local_file_path}")
                    processed_image = await process_input_image(local_file_path, canvas_id, session_id)
                else:
                    # Process URL or data URL directly
                    logger.debug(f"  → Processing URL/data URL: {image_path[:100]}...")
                    processed_image = await process_input_image(image_path, canvas_id, session_id)
                
                if processed_image:
                    logger.debug(f"  ✅ Successfully processed (base64 length: {len(processed_image) if processed_image else 0})")
                    processed_input_images.append(processed_image)
                else:
                    logger.warning(f"  ❌ Failed to process image")
                    failed_images.append(image_path)
            
            logger.info(f"📊 Conversion Summary: {len(processed_input_images)} succeeded, {len(failed_images)} failed")
            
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

            logger.debug(f"Using {len(processed_input_images)} input images for generation")
        elif input_images and is_reference_image_model:
            # For reference images, convert file IDs to URLs/base64 for Freepik API
            # Freepik API expects URLs or base64 data URIs, not file IDs
            processed_input_images = []
            failed_images = []
            
            logger.debug("🔄 Converting reference images for Freepik API")
            
            # Load canvas files if needed
            if not files:
                try:
                    from services.db_service import db_service
                    canvas = await db_service.get_canvas_data(canvas_id)
                    if canvas:
                        canvas_data = canvas.get('data', {})
                        files = canvas_data.get('files', {})
                        logger.debug(f"✅ Loaded canvas files: {len(files)} files")
                except Exception as e:
                    logger.warning(f"⚠️ Failed to load canvas files: {e}")
            
            for idx, image_path in enumerate(input_images):
                logger.debug(f"[{idx+1}] Processing reference image: {image_path}")
                
                # Check if already a URL or base64
                is_url = (isinstance(image_path, str) and 
                         (image_path.startswith('http://') or 
                          image_path.startswith('https://') or 
                          image_path.startswith('data:image/')))
                
                if is_url:
                    # Already a URL or base64, use as-is
                    processed_input_images.append(image_path)
                    logger.debug(f"  ✅ Already URL/base64, using as-is")
                    continue
                
                # Try to convert file ID to URL
                file_id_with_ext = image_path.split('/')[-1] if '/' in image_path else image_path
                file_id_no_ext = file_id_with_ext.split('.')[0]
                
                matched_file_id = None
                image_url = None
                
                # Look up in canvas files
                if files and file_id_with_ext in files:
                    matched_file_id = file_id_with_ext
                    file_data = files.get(file_id_with_ext, {})
                    image_url = file_data.get('dataURL', image_path)
                    logger.debug(f"  ✅ Found in canvas files (with ext)")
                elif files and file_id_no_ext in files:
                    matched_file_id = file_id_no_ext
                    file_data = files.get(file_id_no_ext, {})
                    image_url = file_data.get('dataURL', image_path)
                    logger.debug(f"  ✅ Found in canvas files (no ext)")
                elif files:
                    # Try partial match
                    for fid, fdata in files.items():
                        if (fid == file_id_with_ext or fid == file_id_no_ext or 
                            fid.startswith(file_id_no_ext) or file_id_no_ext in fid):
                            matched_file_id = fid
                            image_url = fdata.get('dataURL', image_path)
                            logger.debug(f"  ✅ Partial match: '{fid}'")
                            break
                
                if matched_file_id and image_url:
                    # Convert relative URLs to full URLs
                    if image_url.startswith('/api/file/'):
                        from services.storage_service import storage_service
                        try:
                            image_url = await storage_service.get_public_url(f"canvases/{matched_file_id}")
                            logger.debug(f"  ✅ Converted to Supabase URL")
                        except:
                            import os
                            port = os.getenv('BACKEND_PORT', '57988')
                            image_url = f"http://localhost:{port}{image_url}"
                            logger.debug(f"  ✅ Converted to local backend URL")
                    
                    processed_input_images.append(image_url)
                    logger.debug(f"  ✅ Using URL: {image_url[:100]}...")
                else:
                    # Try to construct Supabase URL
                    try:
                        from services.storage_service import storage_service
                        image_url = await storage_service.get_public_url(f"canvases/{file_id_with_ext}")
                        processed_input_images.append(image_url)
                        logger.debug(f"  ✅ Constructed Supabase URL")
                    except:
                        logger.warning(f"⚠️ Could not convert file_id {file_id_with_ext} to URL for reference image")
                        failed_images.append(image_path)
            
            logger.info(f"📊 Reference Image Conversion: {len(processed_input_images)} succeeded, {len(failed_images)} failed")
            
            if len(processed_input_images) == 0 and len(input_images) > 0:
                error_msg = f"Failed to convert reference images to URLs. Could not process: {', '.join(failed_images[:3])}"
                logger.error(f"❌ {error_msg}")
                raise ValueError(error_msg)
            
            logger.info(f"✅ Converted {len(processed_input_images)} reference image(s) to URLs for Freepik API")
        else:
            # No input images
            processed_input_images = None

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

    # Save image to canvas with frame metadata
    logger.info(f"💾 Saving image to canvas: {filename}")
    # Use URL from orchestration service if available
    image_url = image_url_from_orchestration
    
    # Safety check: if image_url is a coroutine, await it
    if image_url and hasattr(image_url, '__await__'):
        logger.warning(f"⚠️ image_url is a coroutine, awaiting it...")
        image_url = await image_url
    
    # Ensure image_url is a string
    if image_url and not isinstance(image_url, str):
        logger.warning(f"⚠️ image_url is not a string: {type(image_url)}, setting to None")
        image_url = None
    
    try:
        # Ensure file is uploaded to Supabase BEFORE saving to canvas
        # The image orchestration service should have already uploaded it, but verify
        from services.storage_service import storage_service
        import os
        from services.config_service import FILES_DIR
        
        # If we don't have a URL from orchestration, get it from storage service
        if not image_url:
            image_url = await storage_service.get_public_url(f"canvases/{filename}")
            # Ensure it's a string
            if not isinstance(image_url, str):
                image_url = None
        
        # Check if file exists in Supabase Storage
        file_exists_in_supabase = await storage_service.file_exists(f"canvases/{filename}")
        if not file_exists_in_supabase:
            # Upload to Supabase now
            logger.info(f"📤 File not in Supabase Storage yet, uploading: {filename}")
            file_path = os.path.join(FILES_DIR, filename)
            if os.path.exists(file_path):
                with open(file_path, 'rb') as f:
                    file_data_bytes = f.read()
                
                image_url = await storage_service.upload_file(
                    file_path=filename,
                    file_data=file_data_bytes,
                    content_type=mime_type,
                    directory='canvases'
                )
                # Safety check: ensure it's a string
                if image_url and not isinstance(image_url, str):
                    if hasattr(image_url, '__await__'):
                        logger.warning(f"⚠️ upload_file returned coroutine, awaiting...")
                        image_url = await image_url
                    else:
                        logger.warning(f"⚠️ upload_file returned non-string: {type(image_url)}, using fallback")
                        image_url = await storage_service.get_public_url(f"canvases/{filename}")
                logger.info(f"✅ Uploaded to Supabase Storage: {image_url[:100] if image_url and isinstance(image_url, str) else 'None'}...")
            else:
                logger.warning(f"⚠️ Local file not found: {file_path}")
        
        # If we don't have a URL yet, get it from storage service
        if not image_url:
            image_url = await storage_service.get_public_url(f"canvases/{filename}")
            # Ensure it's a string
            if image_url and not isinstance(image_url, str):
                logger.warning(f"⚠️ get_public_url returned non-string: {type(image_url)}")
                image_url = None
        
        # Final safety check before using .startswith() - ensure image_url is a string
        if image_url and not isinstance(image_url, str):
            logger.error(f"❌ image_url is not a string before startswith check: {type(image_url)}")
            if hasattr(image_url, '__await__'):
                logger.warning(f"⚠️ Awaiting coroutine...")
                image_url = await image_url
            else:
                logger.error(f"❌ Cannot convert {type(image_url)} to string, using fallback")
                image_url = f"/api/file/{filename}"
        
        # Verify it's actually a Supabase URL, not a localhost fallback
        if image_url and isinstance(image_url, str) and (image_url.startswith('http://localhost') or image_url.startswith('http://127.0.0.1')):
                logger.warning(f"⚠️ Got localhost fallback URL, file might not be in Supabase. Uploading now...")
                # Try to upload again
                file_path = os.path.join(FILES_DIR, filename)
                if os.path.exists(file_path):
                    with open(file_path, 'rb') as f:
                        file_data_bytes = f.read()
                    image_url = await storage_service.upload_file(
                        file_path=filename,
                        file_data=file_data_bytes,
                        content_type=mime_type,
                        directory='canvases'
                    )
                    logger.info(f"✅ Uploaded to Supabase Storage: {image_url[:100]}...")
        
        # Ensure we have a valid Supabase URL before saving to canvas
        # If we don't have one yet, try one more time to upload
        if not image_url or (isinstance(image_url, str) and (image_url.startswith('http://localhost') or image_url.startswith('http://127.0.0.1'))):
            logger.warning(f"⚠️ No valid Supabase URL yet, attempting final upload: {filename}")
            file_path = os.path.join(FILES_DIR, filename)
            if os.path.exists(file_path):
                try:
                    with open(file_path, 'rb') as f:
                        file_data_bytes = f.read()
                    
                    image_url = await storage_service.upload_file(
                        file_path=filename,
                        file_data=file_data_bytes,
                        content_type=mime_type,
                        directory='canvases'
                    )
                    logger.info(f"✅ Final upload successful: {image_url[:100]}...")
                except Exception as final_upload_error:
                    logger.error(f"❌ Final upload failed: {final_upload_error}")
                    # Use relative URL as last resort
                    image_url = f"/api/file/{filename}"
                    logger.warning(f"⚠️ Using relative URL: {image_url}")
            else:
                logger.error(f"❌ File not found for final upload: {file_path}")
                image_url = f"/api/file/{filename}"
        
        # Now save to canvas with the Supabase URL
        # Check for placeholder (either editing or new image placeholder)
        placeholder_found = False
        
        # Check if there's a placeholder for this image generation
        if placeholder_element_id:
            # We have a placeholder ID (from editing or from StreamProcessor)
            try:
                from services.canvas_placeholder_service import update_placeholder_with_image
                logger.info(f"🔄 Updating placeholder {placeholder_element_id} with generated image {filename}")
                await update_placeholder_with_image(
                    session_id=session_id,
                    canvas_id=canvas_id,
                    placeholder_element_id=placeholder_element_id,
                    new_file_id=filename,
                    new_file_url=image_url,
                    mime_type=mime_type,
                    width=width,
                    height=height,
                )
                logger.info(f"✅ Placeholder updated with image, URL: {image_url[:100]}...")
                placeholder_found = True
            except Exception as placeholder_error:
                logger.error(f"❌ Failed to update placeholder {placeholder_element_id}: {placeholder_error}")
                logger.exception("Full traceback for placeholder update error:")
                # Don't set placeholder_found = True, so it falls back to creating new element
                # But log this so we can investigate
        else:
            # Try to find a new image placeholder in the canvas
            try:
                from services.db_service import db_service
                canvas = await db_service.get_canvas_data(canvas_id)
                if canvas:
                    canvas_data = canvas.get('data', {})
                    elements = canvas_data.get('elements', [])
                    
                    # Find the most recent new image placeholder (not editing)
                    for element in reversed(elements):
                        custom_data = element.get('customData', {})
                        if custom_data.get('isPlaceholder') and custom_data.get('isNewImage'):
                            # Found a new image placeholder - update it
                            placeholder_element_id = element.get('id')
                            element_status_before = element.get('status', 'unknown')
                            logger.info(f"🔍 Found placeholder element {placeholder_element_id} with status={element_status_before}")
                            
                            try:
                                from services.canvas_placeholder_service import update_placeholder_with_image
                                await update_placeholder_with_image(
                                    session_id=session_id,
                                    canvas_id=canvas_id,
                                    placeholder_element_id=placeholder_element_id,
                                    new_file_id=filename,
                                    new_file_url=image_url,
                                    mime_type=mime_type,
                                    width=width,
                                    height=height,
                                )
                                logger.info(f"✅ Found and updated new image placeholder {placeholder_element_id} with image, URL: {image_url[:100]}...")
                                placeholder_found = True
                                break
                            except Exception as placeholder_error:
                                logger.error(f"❌ Failed to update placeholder {placeholder_element_id}: {placeholder_error}")
                                logger.exception("Full traceback for placeholder update error:")
                                # Continue searching for other placeholders
                                continue
            except Exception as e:
                logger.warning(f"⚠️ Failed to find placeholder: {e}")
        
        if not placeholder_found:
            # No placeholder found - save as new image
            if is_editing_request:
                logger.warning(f"⚠️ Editing request but no placeholder found, saving as new image")
            else:
                logger.info(f"📝 No placeholder found, saving as new image element")
            
            saved_url = await save_image_to_canvas(
                session_id, canvas_id, filename, mime_type, width, height, frame_metadata, image_url=image_url
            )
            # Use the saved URL (which should be our Supabase URL if we provided it)
            image_url = saved_url
            logger.info(f"✅ Image saved to canvas, URL: {image_url[:100]}...")
    except Exception as e:
        logger.error(f"❌ Failed to save image to canvas: {e}")
        logger.exception("Full traceback for canvas save error:")
        # Try to get URL as fallback
        try:
            from services.storage_service import storage_service
            image_url = await storage_service.get_public_url(f"canvases/{filename}")
            if not isinstance(image_url, str):
                image_url = f"/api/file/{filename}"
        except:
            # Last resort: use relative URL (will work if file is accessible)
            image_url = f"/api/file/{filename}"
            logger.warning(f"⚠️ Using fallback URL: {image_url}")

    # Ensure we have a valid URL (prefer Supabase URL, avoid localhost)
    if not image_url:
        image_url = f"/api/file/{filename}"
    
    # ✅ FIX: Ensure we use Supabase URL, never localhost
    # Try to get Supabase URL if we don't have a valid one
    if not image_url or (isinstance(image_url, str) and (image_url.startswith('http://localhost') or image_url.startswith('http://127.0.0.1'))):
        try:
            from services.storage_service import storage_service
            # Try to get Supabase URL
            supabase_url = await storage_service.get_public_url(f"canvases/{filename}")
            if supabase_url and isinstance(supabase_url, str) and not supabase_url.startswith('http://localhost') and not supabase_url.startswith('http://127.0.0.1'):
                image_url = supabase_url
                logger.info(f"✅ Using Supabase URL: {image_url[:100]}...")
            else:
                # Fallback to relative URL
                image_url = f"/api/file/{filename}"
                logger.warning(f"⚠️ Using relative URL fallback: {image_url}")
        except Exception as e:
            logger.warning(f"⚠️ Could not get Supabase URL: {e}, using relative URL")
            image_url = f"/api/file/{filename}"
    
    # Final safety check - ensure image_url is a string
    if not isinstance(image_url, str):
        logger.error(f"❌ image_url is not a string: {type(image_url)}, using fallback")
        image_url = f"/api/file/{filename}"
    
    # Final check - never use localhost in the result
    if image_url.startswith('http://localhost') or image_url.startswith('http://127.0.0.1'):
        image_url = f"/api/file/{filename}"
        logger.warning(f"⚠️ Replaced localhost URL with relative URL: {image_url}")
    
    # Return a clear, unambiguous success message
    # This helps the LLM understand the task is complete and prevents regeneration
    # Return result in markdown image format so it displays as an image in the UI
    # The format ![image_id: filename](url) is recognized by the frontend and displays the image
    result_message = f"![image_id: {filename}]({image_url})"
    logger.info(f"✅ Image generation complete, returning result: {result_message[:100]}...")
    return result_message
