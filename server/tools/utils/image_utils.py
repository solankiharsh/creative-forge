import os
import traceback
from PIL import Image, PngImagePlugin
from io import BytesIO
import base64
import json
from typing import Any, Optional, Tuple
from nanoid import generate
from utils.http_client import HttpClient
from services.config_service import FILES_DIR
from utils.logger_config import logger


def generate_image_id() -> str:
    """Generate unique image ID"""
    return generate(size=10)


def get_safe_file_path(base_dir: str, user_path: str) -> str:
    """
    Safely join a base directory with a user-provided path, preventing path traversal attacks.
    
    Args:
        base_dir: The base directory that the path must stay within
        user_path: The user-provided relative path
        
    Returns:
        The full path if it's safe
        
    Raises:
        ValueError: If the path would escape the base directory
    """
    # Normalize the base directory to an absolute path
    base_dir = os.path.abspath(base_dir)
    
    # Join and normalize the full path
    full_path = os.path.normpath(os.path.join(base_dir, user_path))
    
    # Ensure the resulting path is within the base directory
    try:
        common = os.path.commonpath([base_dir, full_path])
        if common != base_dir:
            raise ValueError(f"Invalid path: path traversal detected in '{user_path}'")
    except ValueError as e:
        if "path traversal" in str(e):
            raise
        # commonpath raises ValueError if paths are on different drives (Windows)
        raise ValueError(f"Invalid path: path traversal detected in '{user_path}'")
    
    return full_path


def read_png_file(path: str) -> bytes:
    """
    Read a PNG image from disk and return the raw binary data.
    
    Args:
        path: Path to the PNG file
        
    Returns:
        Raw bytes of the PNG file
        
    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the file is not a valid PNG
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"PNG file not found: {path}")
    
    with open(path, "rb") as f:
        raw_data = f.read()
    
    # Verify it's a PNG file by checking the magic bytes
    if not raw_data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError(f"File is not a valid PNG: {path}")
    
    logger.debug(f"Successfully read PNG file: {path} ({len(raw_data)} bytes)")
    return raw_data


def read_image_file(path: str) -> bytes:
    """
    Read an image file from disk and return the raw binary data.
    Supports PNG, JPEG, and WebP formats.
    
    Args:
        path: Path to the image file
        
    Returns:
        Raw bytes of the image file
        
    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the file is not a valid image
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Image file not found: {path}")
    
    with open(path, "rb") as f:
        raw_data = f.read()
    
    # Check for common image format magic bytes
    if raw_data.startswith(b'\x89PNG\r\n\x1a\n'):
        logger.debug(f"Detected PNG file: {path}")
    elif raw_data.startswith(b'\xff\xd8\xff'):
        logger.debug(f"Detected JPEG file: {path}")
    elif raw_data.startswith(b'RIFF') and b'WEBP' in raw_data[:12]:
        logger.debug(f"Detected WebP file: {path}")
    else:
        # Try to open with PIL to verify it's a valid image
        try:
            with Image.open(BytesIO(raw_data)) as img:
                img.verify()
            logger.debug(f"Detected valid image file: {path}")
        except Exception as e:
            raise ValueError(f"File is not a valid image: {path} - {e}")
    
    logger.debug(f"Successfully read image file: {path} ({len(raw_data)} bytes)")
    return raw_data


async def get_image_info_and_save(
    url: str,
    file_path_without_extension: str,
    is_b64: bool = False,
    metadata: Optional[dict[str, Any]] = None,
) -> Tuple[str, int, int, str]:
    """
    Download image from URL or decode base64, convert to PNG and save with metadata

    Args:
        url: Image URL or base64 string
        file_path_without_extension: File path without extension
        is_b64: Whether the url is a base64 string
        metadata: Optional metadata to be saved in PNG info

    Returns:
        tuple[str, int, int, str]: (mime_type, width, height, extension) - always PNG
    """
    try:
        # Handle different input types
        if isinstance(url, bytes):
            # If url is binary data (PNG/JPEG), use it directly
            logger.info("URL is binary data, using directly")
            image_data = url
        elif is_b64:
            # Ensure url is a string for base64 processing
            if isinstance(url, bytes):
                url = url.decode('utf-8')
            
            # Handle both data URL format and raw base64 string
            if url.startswith('data:image/'):
                # Full data URL format: data:image/png;base64,<data>
                try:
                    header, data = url.split(',', 1)
                    image_data = base64.b64decode(data)
                except Exception as e:
                    raise ValueError(f"Invalid base64 data URL: {e}")
            else:
                # Raw base64 string (from Google API, etc.)
                try:
                    image_data = base64.b64decode(url)
                except Exception as e:
                    raise ValueError(f"Invalid base64 data: {e}")
        else:
            # Ensure url is a string for URL processing
            if isinstance(url, bytes):
                url = url.decode('utf-8')
            
            # Validate URL
            if not url.startswith(('http://', 'https://')):
                raise ValueError(f"Invalid URL: {url}")
            
            # Fetch the image asynchronously
            async with HttpClient.create_aiohttp() as session:
                async with session.get(url) as response:
                    if response.status != 200:
                        raise ValueError(f"Failed to fetch image: HTTP {response.status}")
                    # Read the image content as bytes
                    image_data = await response.read()

        # Add image format validation
        try:
            with Image.open(BytesIO(image_data)) as img:
                # Verify the image can be opened
                img.verify()
        except Exception as e:
            raise ValueError(f"Cannot identify image format: {e}")

        # Re-open the image for processing (verify() closes it)
        image = Image.open(BytesIO(image_data))
        width, height = image.size

        # Store original format for debugging
        original_format = image.format or 'Unknown'
        logger.debug(f"Converting {original_format} image to PNG: {width}x{height}")

        # Handle different color modes properly for PNG conversion
        if image.mode == 'P':
            # Palette mode - convert to RGBA to preserve potential transparency
            if 'transparency' in image.info:
                image = image.convert('RGBA')
            else:
                image = image.convert('RGB')
        elif image.mode == 'LA':
            # Grayscale with alpha - convert to RGBA
            image = image.convert('RGBA')
        elif image.mode == 'L':
            # Grayscale - can stay as L or convert to RGB
            # PNG supports grayscale, so we can keep it
            pass
        elif image.mode == 'CMYK':
            # CMYK mode - convert to RGB
            image = image.convert('RGB')
        elif image.mode in ('RGB', 'RGBA'):
            # Already compatible with PNG
            pass
        else:
            # For any other modes, convert to RGB as a safe fallback
            logger.warning(f"Warning: Unusual color mode {image.mode}, converting to RGB")
            image = image.convert('RGB')

        # Unified format: always PNG
        extension = 'png'
        mime_type = 'image/png'

        # Prepare PNG info for metadata
        pnginfo = PngImagePlugin.PngInfo()

        # Add original format info
        pnginfo.add_text("original_format", original_format)

        if metadata:
            for key, value in metadata.items():
                try:
                    # Handle different value types
                    if isinstance(value, (dict, list)):
                        # Serialize complex types as JSON
                        text_value = json.dumps(value, ensure_ascii=False)
                    elif value is None:
                        text_value = "null"
                    else:
                        # Convert to string
                        text_value = str(value)

                    pnginfo.add_text(str(key), text_value)
                except Exception as e:
                    logger.warning(f"Warning: Failed to add metadata key '{key}': {e}")
                    logger.exception("Full exception details:")

        # Save as PNG with metadata
        file_path = f"{file_path_without_extension}.{extension}"

        # Save with optimizations and metadata
        if metadata or original_format != 'PNG':
            image.save(file_path, format='PNG', optimize=True, pnginfo=pnginfo)
        else:
            image.save(file_path, format='PNG', optimize=True)

        logger.debug(f"Successfully saved as PNG: {file_path}")
        return mime_type, width, height, extension

    except Exception as e:
        logger.error(f"Image processing error: {e}")
        logger.error(f"Image processing error details: {traceback.format_exc()}")
        raise


# Canvas-related utilities have been moved to tools/image_generation/image_canvas_utils.py


# Canvas element generation moved to tools/image_generation/image_canvas_utils.py


# Canvas saving functionality moved to tools/image_generation/image_canvas_utils.py


# Image generation orchestration moved to tools/image_generation/image_generation_core.py
# Notification functions moved to tools/image_generation/image_canvas_utils.py


async def process_input_image(
    input_image: str | None,
    canvas_id: str | None = None,
    session_id: str | None = None
) -> str | None:
    """
    Process input image and convert to base64 format

    Args:
        input_image: Image file path, file_id, base64 data URL, or HTTP/HTTPS URL
        canvas_id: Optional canvas ID to look up file_id in canvas files
        session_id: Optional session ID for context

    Returns:
        Base64 encoded image with data URL, or None if no image
    """
    if not input_image:
        return None

    try:
        # Handle different input types
        if isinstance(input_image, bytes):
            # If input is already bytes (PNG binary data), convert directly
            logger.info("Input is binary data, converting to base64")
            b64_data = base64.b64encode(input_image).decode('utf-8')
            data_url = f"data:image/png;base64,{b64_data}"
            return data_url
        
        # If it's already a data URL, return it as-is
        if input_image.startswith('data:image/'):
            logger.info("Input image is already a data URL, using as-is")
            return input_image
        
        # If it's a URL (HTTP/HTTPS), download it first
        if input_image.startswith('http://') or input_image.startswith('https://'):
            logger.info(f"Downloading image from URL: {input_image[:100]}...")
            try:
                import aiohttp
                import ssl
                # Create SSL context that doesn't verify certificates (for Supabase SSL issues)
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
                
                connector = aiohttp.TCPConnector(ssl=ssl_context)
                async with aiohttp.ClientSession(connector=connector) as session:
                    async with session.get(input_image) as response:
                        if response.status == 200:
                            image_data = await response.read()
                            # Try to determine mime type from response headers
                            content_type = response.headers.get('Content-Type', 'image/png')
                            if not content_type.startswith('image/'):
                                # Fallback: try to detect from file extension or magic bytes
                                if input_image.lower().endswith(('.jpg', '.jpeg')):
                                    content_type = 'image/jpeg'
                                elif input_image.lower().endswith('.webp'):
                                    content_type = 'image/webp'
                                else:
                                    content_type = 'image/png'
                            
                            b64_data = base64.b64encode(image_data).decode('utf-8')
                            data_url = f"data:{content_type};base64,{b64_data}"
                            logger.info(f"✅ Successfully downloaded and converted image from URL ({len(image_data)} bytes)")
                            return data_url
                        else:
                            logger.error(f"Failed to download image: HTTP {response.status}")
                            return None
            except Exception as e:
                logger.error(f"Error downloading image from URL {input_image}: {e}")
                return None
        
        # Check if it's a file_id that needs to be looked up in canvas files
        # file_ids typically start with 'im_' and have .png extension
        is_likely_file_id = (
            (input_image.startswith('im_') or input_image.startswith('im')) and
            ('.png' in input_image or '.jpg' in input_image or '.jpeg' in input_image or '.' not in input_image)
        )
        
        if is_likely_file_id and canvas_id:
            # Try to look up file_id in canvas files
            try:
                from services.db_service import db_service
                canvas = await db_service.get_canvas_data(canvas_id)
                if canvas:
                    canvas_data = canvas.get('data', {})
                    files = canvas_data.get('files', {})
                    
                    # Extract file_id (with and without extension)
                    file_id_with_ext = input_image
                    file_id_no_ext = input_image.split('.')[0]
                    
                    # Look up in canvas files
                    file_data = None
                    if file_id_with_ext in files:
                        file_data = files[file_id_with_ext]
                    elif file_id_no_ext in files:
                        file_data = files[file_id_no_ext]
                    else:
                        # Try partial match
                        for fid, fdata in files.items():
                            if fid.startswith(file_id_no_ext) or file_id_no_ext in fid:
                                file_data = fdata
                                break
                    
                    if file_data:
                        url = file_data.get('dataURL', '')
                        if url:
                            logger.info(f"📁 Found file_id {input_image} in canvas, using URL: {url[:100]}...")
                            # Recursively call with the URL (will download and convert)
                            return await process_input_image(url, canvas_id, session_id)
            except Exception as e:
                logger.warning(f"⚠️ Failed to look up file_id in canvas: {e}")
                # Continue to try as local file path
        
        # Try the input as-is first (file path) - use safe path to prevent traversal
        try:
            full_path = get_safe_file_path(FILES_DIR, input_image)
        except ValueError as e:
            logger.error(f"Path traversal attempt detected: {e}")
            return None
        
        # If file doesn't exist and has no extension, try adding .png
        if not os.path.exists(full_path) and '.' not in input_image:
            try:
                full_path = get_safe_file_path(FILES_DIR, f"{input_image}.png")
            except ValueError:
                pass  # Keep original full_path
        
        # If still doesn't exist, try other common extensions
        if not os.path.exists(full_path):
            for ext in ['.jpg', '.jpeg', '.webp']:
                try:
                    test_path = get_safe_file_path(FILES_DIR, f"{input_image}{ext}")
                    if os.path.exists(test_path):
                        full_path = test_path
                        break
                except ValueError:
                    continue  # Skip invalid paths
        
        if not os.path.exists(full_path):
            logger.warning(f"Warning: Image file not found: {full_path}")
            return None

        # Read image file in binary mode to avoid UTF-8 decoding issues
        image_data = read_image_file(full_path)
        
        # Determine mime type from file extension
        ext = os.path.splitext(input_image)[1].lower()
        mime_type_map = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.webp': 'image/webp',
        }
        mime_type = mime_type_map.get(ext, 'image/jpeg')

        # Convert binary data to base64
        b64_data = base64.b64encode(image_data).decode('utf-8')
        data_url = f"data:{mime_type};base64,{b64_data}"
        return data_url

    except Exception as e:
        logger.error(f"Error processing image {input_image}: {e}")
        logger.error(f"Error details: {traceback.format_exc()}")
        return None
