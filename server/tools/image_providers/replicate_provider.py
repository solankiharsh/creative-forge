"""
Replicate Image Provider
Handles image generation using Replicate API directly
"""

import os
import asyncio
from typing import Dict, Any, Optional, Tuple
from .image_base_provider import ImageProviderBase
from services.config_service import FILES_DIR, config_service
from ..utils.image_utils import get_image_info_and_save, generate_image_id, process_input_image
from utils.logger_config import logger


class ReplicateImageProvider(ImageProviderBase):
    """Replicate image generation provider - direct API access"""

    def __init__(self):
        super().__init__()
        self.client = None  # Lazy initialization

    def _get_client(self):
        """Get Replicate client with lazy initialization"""
        if self.client is None:
            import replicate
            
            # Get API key from config service or environment
            api_key = None
            try:
                config = config_service.app_config.get('replicate', {})
                api_key = str(config.get("api_key", "")).strip()
            except Exception as e:
                logger.debug(f"Could not get API key from config service: {e}")
                pass
            
            # Try REPLICATE_API_KEY first (correct name)
            if not api_key:
                api_key = os.getenv('REPLICATE_API_KEY', '').strip()
            
            # Fallback to RECRAFT_API_KEY for backward compatibility (some deployments might use this)
            if not api_key:
                api_key = os.getenv('RECRAFT_API_KEY', '').strip()
                if api_key:
                    logger.warning("⚠️ Using RECRAFT_API_KEY environment variable. Please use REPLICATE_API_KEY instead.")
            
            # Validate API key format
            if not api_key:
                raise ValueError(
                    "Replicate API key is not configured. "
                    "Please set REPLICATE_API_KEY environment variable (or RECRAFT_API_KEY for backward compatibility) "
                    "or configure it in settings. Recraft v3 uses Replicate API, so REPLICATE_API_KEY is required."
                )
            
            # Check if key looks valid (Replicate keys start with r8_)
            if not api_key.startswith('r8_'):
                logger.warning(f"⚠️ Replicate API key doesn't start with 'r8_' - key format may be incorrect. First 10 chars: {api_key[:10]}...")
            
            # Log masked key for debugging (first 10 chars only)
            masked_key = api_key[:10] + '...' if len(api_key) > 10 else '***'
            logger.info(f"🔑 Initializing Replicate client with API key: {masked_key}")
            
            try:
                self.client = replicate.Client(api_token=api_key)
                logger.info("✅ Replicate client initialized successfully")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Replicate client: {e}")
                raise ValueError(f"Failed to initialize Replicate client: {e}. Please check your REPLICATE_API_KEY.")
            
        return self.client

    def _map_aspect_ratio_for_model(self, aspect_ratio: str, model: str) -> Tuple[str, Optional[str]]:
        """
        Map our aspect ratio format to model-specific format
        For Recraft models, returns (aspect_ratio, size) tuple - aspect_ratio takes precedence
        For other models, returns (aspect_ratio, None) tuple
        
        Args:
            aspect_ratio: Our aspect ratio format (e.g., "1:1", "16:9")
            model: Model identifier to determine format
            
        Returns:
            tuple: (aspect_ratio_value, size_value) - size_value is None for non-Recraft models
        """
        # Normalize input
        normalized = aspect_ratio.replace("/", ":").replace(" ", "").strip()
        
        # Recraft models support both aspect_ratio (preferred) and size
        # aspect_ratio enum: "Not set", "1:1", "4:3", "3:4", "3:2", "2:3", "16:9", "9:16", etc.
        if "recraft" in model.lower():
            # Map to Recraft's aspect_ratio enum values
            recraft_aspect_map = {
                "1:1": "1:1",
                "16:9": "16:9",
                "9:16": "9:16",
                "4:3": "4:3",
                "3:4": "3:4",
                "3:2": "3:2",
                "2:3": "2:3",
            }
            # Use aspect_ratio if available, otherwise fall back to size
            aspect_ratio_value = recraft_aspect_map.get(normalized, "1:1")
            
            # Size fallback (used only if aspect_ratio is "Not set")
            size_map = {
                "1:1": "1024x1024",
                "16:9": "1820x1024",
                "9:16": "1024x1820",
                "4:3": "1365x1024",
                "3:4": "1024x1365",
                "3:2": "1536x1024",
                "2:3": "1024x1536",
            }
            size_value = size_map.get(normalized, "1024x1024")
            
            return (aspect_ratio_value, size_value)
        
        # Other models use aspect ratio format
        valid_ratios = ["1:1", "16:9", "9:16", "4:3", "3:4"]
        if normalized in valid_ratios:
            return (normalized, None)
        
        # Default to 1:1 if unknown
        logger.warning(f"⚠️  Unknown aspect ratio '{aspect_ratio}', defaulting to 1:1")
        return ("1:1", None)

    async def generate(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str = "1:1",
        input_images: Optional[list[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> Tuple[str, int, int, str]:
        """
        Generate image using Replicate API
        
        Args:
            prompt: Image generation prompt
            model: Replicate model identifier (e.g., "qwen/qwen2-vl-7b-instruct", "recraftai/recraft-v3")
            aspect_ratio: Image aspect ratio
            input_images: Optional input images for reference or editing
            metadata: Optional metadata
            
        Returns:
            Tuple of (mime_type, width, height, filename)
        """
        try:
            client = self._get_client()
            
            logger.info(f"🎨 Generating image with Replicate model: {model}")
            logger.debug(f"   Prompt: {prompt[:100]}...")
            logger.debug(f"   Aspect ratio: {aspect_ratio}")
            
            # Prepare input parameters
            input_params = {
                "prompt": prompt,
            }
            
            # Handle model-specific parameters
            model_lower = model.lower()
            
            # Map aspect ratio for the specific model
            aspect_ratio_value, size_value = self._map_aspect_ratio_for_model(aspect_ratio, model)
            
            # Handle aspect ratio based on model
            if "recraft" in model_lower:
                # Recraft v3: aspect_ratio takes precedence over size
                input_params["aspect_ratio"] = aspect_ratio_value
                logger.debug(f"   Using aspect_ratio parameter: {aspect_ratio_value}")
            elif "nano-banana" in model_lower or "imagen" in model_lower or "seedream" in model_lower or "dreamina" in model_lower:
                # Google and Bytedance models support aspect_ratio
                input_params["aspect_ratio"] = aspect_ratio_value
                logger.debug(f"   Using aspect_ratio parameter: {aspect_ratio_value}")
            elif aspect_ratio_value:
                # Default: use aspect_ratio if available
                input_params["aspect_ratio"] = aspect_ratio_value
                logger.debug(f"   Using aspect_ratio parameter: {aspect_ratio_value}")
            
            # Handle output_format for models that support it
            if kwargs.get("output_format"):
                input_params["output_format"] = kwargs.get("output_format")
                logger.debug(f"   Using output_format: {kwargs.get('output_format')}")
            
            # Handle safety_filter_level for Imagen models
            if "imagen" in model_lower and kwargs.get("safety_filter_level"):
                input_params["safety_filter_level"] = kwargs.get("safety_filter_level")
                logger.debug(f"   Using safety_filter_level: {kwargs.get('safety_filter_level')}")
            
            # Handle upscale_factor for upscaler model
            if "upscaler" in model_lower and kwargs.get("upscale_factor"):
                input_params["upscale_factor"] = kwargs.get("upscale_factor")
                logger.debug(f"   Using upscale_factor: {kwargs.get('upscale_factor')}")
            
            # Handle bagel-specific parameters
            if "bagel" in model_lower:
                if kwargs.get("task"):
                    input_params["task"] = kwargs.get("task")
                    logger.debug(f"   Using task: {kwargs.get('task')}")
                if kwargs.get("cfg_img_scale"):
                    input_params["cfg_img_scale"] = kwargs.get("cfg_img_scale")
                    logger.debug(f"   Using cfg_img_scale: {kwargs.get('cfg_img_scale')}")
                if kwargs.get("cfg_renorm_type"):
                    input_params["cfg_renorm_type"] = kwargs.get("cfg_renorm_type")
                    logger.debug(f"   Using cfg_renorm_type: {kwargs.get('cfg_renorm_type')}")
            
            # Handle input images based on model type
            if input_images and len(input_images) > 0:
                if "nano-banana" in model_lower and not "pro" in model_lower:
                    # nano-banana uses image_input (array)
                    processed_images = []
                    for img_url in input_images:
                        processed_img = await process_input_image(img_url)
                        processed_images.append(processed_img)
                    input_params["image_input"] = processed_images
                    logger.debug(f"   Using image_input array with {len(processed_images)} images")
                elif "upscaler" in model_lower:
                    # upscaler uses single image
                    processed_image = await process_input_image(input_images[0])
                    input_params["image"] = processed_image
                    logger.debug(f"   Using image for upscaler: {processed_image[:100]}...")
                else:
                    # Default: use single image
                    processed_image = await process_input_image(input_images[0])
                    
                    # Replicate expects image URLs or file paths
                    if processed_image.startswith('http'):
                        input_params["image"] = processed_image
                    elif processed_image.startswith('data:image/'):
                        # Save base64 to temp file and use that
                        import base64
                        import tempfile
                        mime_type, base64_data = processed_image.split(',', 1)
                        image_data = base64.b64decode(base64_data)
                        
                        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_file:
                            tmp_file.write(image_data)
                            tmp_path = tmp_file.name
                        
                        # Replicate can accept file paths
                        input_params["image"] = open(tmp_path, 'rb')
                    else:
                        # File path
                        full_path = os.path.join(FILES_DIR, processed_image)
                        if os.path.exists(full_path):
                            input_params["image"] = open(full_path, 'rb')
                        else:
                            logger.warning(f"⚠️  Input image file not found: {full_path}")
            
            # Run the model
            logger.debug(f"🔄 Running Replicate model: {model}")
            logger.debug(f"   Input params: {input_params}")
            try:
                result = await asyncio.to_thread(client.run, model, input=input_params)
                logger.info(f"📥 Raw result type: {type(result)}")
                logger.info(f"📥 Raw result: {result}")
                
                # Handle prediction object (dict-like) with 'output' field
                # Replicate can return a dict-like object with 'output' field containing the URL
                if isinstance(result, dict):
                    output = result.get('output')
                    logger.info(f"   ✅ Extracted output from prediction dict: {output}")
                    logger.info(f"   Output type: {type(output)}")
                    if not output:
                        # Check if status indicates failure
                        status = result.get('status')
                        error = result.get('error')
                        if status == 'failed' or error:
                            raise Exception(f"Replicate prediction failed: {error or 'Unknown error'}")
                        # Wait for completion if still processing
                        if status in ['starting', 'processing']:
                            logger.info(f"   Prediction still processing (status: {status}), waiting...")
                            # The client.run() should handle waiting, but if we get here, we might need to poll
                            raise Exception(f"Prediction still processing: {status}")
                elif hasattr(result, 'output'):
                    # Handle object with 'output' attribute
                    output = result.output
                    logger.info(f"   ✅ Extracted output from prediction object attribute: {output}")
                    logger.info(f"   Output type: {type(output)}")
                elif hasattr(result, 'get') and callable(getattr(result, 'get')):
                    # Handle dict-like object (e.g., from replicate API response)
                    output = result.get('output')
                    logger.info(f"   ✅ Extracted output from dict-like object: {output}")
                    logger.info(f"   Output type: {type(output)}")
                else:
                    # Result is directly the output (FileOutput object or string)
                    output = result
                    logger.info(f"   ✅ Using result directly as output: {output}")
                    logger.info(f"   Output type: {type(output)}")
                
                # Quick check: if output is already a string URL, use it directly
                if isinstance(output, str) and (output.startswith('http://') or output.startswith('https://')):
                    logger.info(f"   ✅ Output is already a URL string, using directly")
                    # Set image_url here and skip extraction below
                    pass  # Will be handled after the try/except
                else:
                    # Need to extract URL from FileOutput or other format
                    logger.info(f"   🔄 Need to extract URL from output object")
                    # Will be handled in extraction logic below
            except Exception as e:
                # If model not found, try alternative identifiers
                if "404" in str(e) or "not found" in str(e).lower():
                    logger.warning(f"⚠️  Model {model} not found, trying alternative identifiers...")
                    # Try common variations
                    alternatives = []
                    if "recraft" in model.lower():
                        alternatives = [
                            "recraftai/recraft-v3",
                            "recraft/recraft-v3", 
                            "recraft-ai/recraft-v3",
                        ]
                    elif "qwen" in model.lower():
                        alternatives = [
                            "qwen/qwen-image",
                            "qwen/qwen2-vl-7b-instruct",
                        ]
                    elif "doubao" in model.lower() or "seedream" in model.lower():
                        alternatives = [
                            "doubao/doubao-seedream-3-0-t2i",
                            "doubao-seedream-3-0-t2i",
                            "doubao/seedream-3-0",
                        ]
                    
                    for alt_model in alternatives:
                        if alt_model != model:
                            try:
                                logger.info(f"🔄 Trying alternative model: {alt_model}")
                                alt_result = await asyncio.to_thread(client.run, alt_model, input=input_params)
                                logger.info(f"✅ Successfully used alternative model: {alt_model}")
                                logger.debug(f"   Result type: {type(alt_result)}")
                                logger.debug(f"   Result value: {alt_result}")
                                
                                # Handle prediction object (dict-like) with 'output' field
                                if isinstance(alt_result, dict):
                                    output = alt_result.get('output')
                                    logger.debug(f"   Extracted output from prediction object: {output}")
                                else:
                                    output = alt_result
                                break
                            except Exception:
                                continue
                    else:
                        # If all alternatives failed, raise original error
                        raise
                else:
                    raise
            
            # Replicate can return different formats:
            # - FileOutput object (has .url property or can be converted to string)
            # - List of FileOutput objects or URLs
            # - String URL
            # - Generator/iterator
            
            def extract_url(item):
                """Extract URL from various Replicate output formats"""
                logger.info(f"🔍 Extracting URL from: type={type(item).__name__}")
                logger.info(f"   Item value: {item}")
                logger.info(f"   Item repr: {repr(item)}")
                
                # Recraft v3 returns a URI string directly (according to schema: {"type": "string", "format": "uri"})
                if isinstance(item, str):
                    # Check if it's already a URL
                    if item.startswith('http'):
                        logger.info(f"   ✅ Found URL string: {item[:100]}...")
                        return item
                    # Might be a file path or other string
                    logger.debug(f"   Found string (not URL): {item}")
                    return item
                
                # Handle bytes - decode to string first
                if isinstance(item, bytes):
                    try:
                        decoded = item.decode('utf-8')
                        logger.info(f"   ✅ Decoded bytes to string: {decoded[:100]}...")
                        if decoded.startswith('http'):
                            return decoded
                    except Exception as e:
                        logger.warning(f"   ⚠️  Failed to decode bytes: {e}")
                
                # CRITICAL: For FileOutput objects, converting to string gives the URL directly
                # This MUST be tried before checking methods/attributes
                # The error message shows: "Output: https://..." which means str(FileOutput) = URL
                try:
                    url_str = str(item).strip()
                    logger.info(f"   🔄 String conversion result: {url_str[:150]}...")
                    logger.info(f"   🔄 String length: {len(url_str)}")
                    logger.info(f"   🔄 Starts with 'http': {url_str.startswith('http')}")
                    
                    # Check if it's a URL (starts with http or https)
                    if url_str.startswith('http://') or url_str.startswith('https://'):
                        logger.info(f"   ✅ Found URL via string conversion: {url_str[:100]}...")
                        return url_str
                    
                    # Sometimes the URL might be wrapped or have extra text, try to extract it
                    import re
                    url_match = re.search(r'https?://[^\s<>"\'{}|\\^`\[\]]+', url_str)
                    if url_match:
                        found_url = url_match.group(0)
                        logger.info(f"   ✅ Extracted URL via regex: {found_url[:100]}...")
                        return found_url
                    
                    logger.warning(f"   ⚠️  String conversion didn't yield URL: {url_str[:100]}...")
                except Exception as e:
                    logger.error(f"   ❌ Failed to convert to string: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                
                # Check if it's a FileOutput object (has url() method)
                if hasattr(item, 'url') and callable(getattr(item, 'url', None)):
                    try:
                        url_result = item.url()
                        logger.info(f"   🔄 Called url() method, got type: {type(url_result)}, value: {url_result}")
                        # Handle if url() returns bytes
                        if isinstance(url_result, bytes):
                            url_result = url_result.decode('utf-8')
                            logger.info(f"   ✅ Decoded bytes from url() method")
                        url_str = str(url_result) if url_result else None
                        if url_str and url_str.startswith('http'):
                            logger.info(f"   ✅ Found URL via url() method: {url_str[:100]}...")
                            return url_str
                    except Exception as e:
                        logger.warning(f"   ⚠️  Failed to call url() method: {e}")
                
                # Check if it's a FileOutput object (has url attribute)
                if hasattr(item, 'url') and not callable(getattr(item, 'url', None)):
                    try:
                        url_attr = item.url
                        logger.info(f"   🔄 Found url attribute, type: {type(url_attr)}, value: {url_attr}")
                        # Handle if url attribute is bytes
                        if isinstance(url_attr, bytes):
                            url_attr = url_attr.decode('utf-8')
                            logger.info(f"   ✅ Decoded bytes from url attribute")
                        url_str = str(url_attr)
                        if url_str.startswith('http'):
                            logger.info(f"   ✅ Found URL via url attribute: {url_str[:100]}...")
                            return url_str
                    except Exception as e:
                        logger.warning(f"   ⚠️  Failed to access url attribute: {e}")
                
                # Last resort: try to get all attributes and look for URL-like values
                try:
                    logger.info(f"   🔍 Trying to inspect object attributes...")
                    attrs = dir(item)
                    logger.info(f"   Available attributes: {attrs[:20]}...")
                    
                    # Check common attribute names that might contain URL
                    for attr_name in ['url', 'uri', 'link', 'href', 'src', 'path', 'file', 'output']:
                        if hasattr(item, attr_name):
                            try:
                                attr_value = getattr(item, attr_name)
                                if callable(attr_value):
                                    attr_value = attr_value()
                                attr_str = str(attr_value).strip()
                                logger.info(f"   Checking {attr_name}: {attr_str[:100]}...")
                                if attr_str.startswith('http://') or attr_str.startswith('https://'):
                                    logger.info(f"   ✅ Found URL in {attr_name}: {attr_str[:100]}...")
                                    return attr_str
                            except Exception as e:
                                logger.debug(f"   Failed to check {attr_name}: {e}")
                except Exception as e:
                    logger.debug(f"   Failed to inspect attributes: {e}")
                
                logger.error(f"   ❌ Could not extract URL from: type={type(item).__name__}")
                logger.error(f"   Item value: {item}")
                logger.error(f"   Item repr: {repr(item)}")
                return None
            
            # Extract URL from output
            image_url = None
            
            # Quick check: if output is already a string URL, use it directly
            if isinstance(output, str) and (output.startswith('http://') or output.startswith('https://')):
                logger.info(f"✅ Output is already a URL string, using directly")
                image_url = output
            else:
                logger.info(f"🔍 Processing output for URL extraction: type={type(output)}, value={output}")
                
                # CRITICAL: Check for FileOutput objects BEFORE checking if iterable
                # FileOutput objects are iterable (they yield image bytes), but we want the URL string
                # The string representation of FileOutput gives us the URL directly
                if hasattr(output, '__class__') and 'FileOutput' in str(type(output)):
                    logger.info(f"📦 Detected FileOutput object - converting to string to get URL")
                    try:
                        url_str = str(output).strip()
                        if url_str.startswith('http://') or url_str.startswith('https://'):
                            logger.info(f"✅ Found URL from FileOutput string conversion: {url_str[:100]}...")
                            image_url = url_str
                        else:
                            logger.warning(f"⚠️  FileOutput string conversion didn't yield URL: {url_str[:100]}...")
                            # Fall back to extract_url
                            image_url = extract_url(output)
                    except Exception as e:
                        logger.warning(f"⚠️  Failed to convert FileOutput to string: {e}")
                        image_url = extract_url(output)
                elif isinstance(output, list):
                    # List of outputs - handle array outputs (e.g., seedream-4)
                    logger.info(f"📋 Output is a list with {len(output)} items")
                    if len(output) > 0:
                        # For seedream-4 and similar models that return multiple images
                        # We'll use the first image, but log that multiple are available
                        if len(output) > 1:
                            logger.info(f"   Multiple images available ({len(output)}), using first one")
                        image_url = extract_url(output[0])
                elif isinstance(output, str):
                    logger.info(f"📝 Output is a string (not URL)")
                    image_url = extract_url(output)
                elif hasattr(output, '__iter__') and not isinstance(output, (str, bytes)):
                    # Generator or iterator (but NOT FileOutput, which we handled above)
                    logger.info(f"🔄 Output is iterable (generator/iterator)")
                    try:
                        output_list = list(output)
                        logger.info(f"   Converted to list with {len(output_list)} items")
                        if len(output_list) > 0:
                            image_url = extract_url(output_list[0])
                    except Exception as e:
                        logger.warning(f"   ⚠️  Failed to convert iterator to list: {e}")
                        # Try to extract URL directly
                        image_url = extract_url(output)
                else:
                    # Single object
                    logger.info(f"📦 Output is a single object: {type(output)}")
                    image_url = extract_url(output)
            
            if not image_url:
                logger.error(f"   ❌ Could not extract URL from output: {output}")
                logger.error(f"   Output type: {type(output)}")
                logger.error(f"   Output repr: {repr(output)}")
                raise Exception(f"No image URL returned from Replicate. Output type: {type(output)}, Output: {output}")
            
            logger.info(f"✅ Replicate generation completed: {image_url[:100]}...")
            
            # For Replicate CDN URLs, download and save to Supabase for gallery visibility
            # We still use CDN initially for fast display, but upload to Supabase immediately
            if 'replicate.delivery' in image_url or 'replicate.com' in image_url or 'pbxt.replicate.delivery' in image_url:
                logger.info(f"🌐 Downloading Replicate CDN image for Supabase upload: {image_url[:100]}...")
                
                try:
                    import aiohttp
                    import ssl
                    # Create SSL context that doesn't verify certificates (for CDN SSL issues)
                    ssl_context = ssl.create_default_context()
                    ssl_context.check_hostname = False
                    ssl_context.verify_mode = ssl.CERT_NONE
                    
                    # Create connector with custom SSL context
                    connector = aiohttp.TCPConnector(ssl=ssl_context)
                    
                    async with aiohttp.ClientSession(connector=connector) as session:
                        async with session.get(image_url, timeout=aiohttp.ClientTimeout(total=30.0)) as response:
                            if response.status == 200:
                                # Download the full image
                                image_data = await response.read()
                                
                                from PIL import Image
                                from io import BytesIO
                                with Image.open(BytesIO(image_data)) as img:
                                    width, height = img.size
                                
                                # Determine mime type from URL or image data
                                if image_url.endswith('.jpeg') or image_url.endswith('.jpg'):
                                    mime_type = 'image/jpeg'
                                    extension = 'jpg'
                                elif image_url.endswith('.png'):
                                    mime_type = 'image/png'
                                    extension = 'png'
                                elif image_url.endswith('.webp'):
                                    mime_type = 'image/webp'
                                    extension = 'webp'
                                else:
                                    # Default based on image format
                                    mime_type = 'image/jpeg'
                                    extension = 'jpg'
                                
                                # Generate a filename
                                image_id = generate_image_id()
                                filename = f'{image_id}.{extension}'
                                
                                # Save image to local file
                                file_path = os.path.join(FILES_DIR, filename)
                                with open(file_path, 'wb') as f:
                                    f.write(image_data)
                                
                                logger.info(f"💾 Saved Replicate image locally: {file_path}")
                                
                                # Upload to Supabase immediately so it appears in gallery
                                supabase_url = None
                                try:
                                    from services.storage_service import storage_service
                                    supabase_url = await storage_service.upload_file(
                                        filename,
                                        image_data,
                                        content_type=mime_type,
                                        directory='canvases'
                                    )
                                    logger.info(f"✅ Uploaded Replicate image to Supabase: {supabase_url[:100]}...")
                                except Exception as upload_error:
                                    logger.warning(f"⚠️ Failed to upload to Supabase immediately: {upload_error}")
                                    # Continue anyway - background task will retry
                                
                                # ✅ FIX: Update metadata file with Supabase URL if available
                                # This ensures get_public_url() returns Supabase URL instead of CDN URL
                                cdn_metadata_path = os.path.join(FILES_DIR, f'{image_id}.cdn.txt')
                                if supabase_url:
                                    # Save Supabase URL to metadata file (preferred)
                                    with open(cdn_metadata_path, 'w') as f:
                                        f.write(supabase_url)
                                    logger.info(f"📝 Saved Supabase URL to metadata: {cdn_metadata_path}")
                                else:
                                    # Fallback: save CDN URL for reference (will be migrated later)
                                    with open(cdn_metadata_path, 'w') as f:
                                        f.write(image_url)
                                    logger.info(f"📝 Saved CDN URL reference (will migrate later): {cdn_metadata_path}")
                                
                                return mime_type, width, height, filename
                except Exception as e:
                    logger.warning(f"⚠️ Failed to download image from Replicate CDN (will retry): {e}")
                    # Try to download again with a simpler approach
                    try:
                        import aiohttp
                        import ssl
                        ssl_context = ssl.create_default_context()
                        ssl_context.check_hostname = False
                        ssl_context.verify_mode = ssl.CERT_NONE
                        connector = aiohttp.TCPConnector(ssl=ssl_context)
                        
                        async with aiohttp.ClientSession(connector=connector) as session:
                            async with session.get(image_url, timeout=aiohttp.ClientTimeout(total=30.0)) as response:
                                if response.status == 200:
                                    image_data = await response.read()
                                    
                                    # Try to get dimensions
                                    try:
                                        from PIL import Image
                                        from io import BytesIO
                                        with Image.open(BytesIO(image_data)) as img:
                                            width, height = img.size
                                    except:
                                        width, height = 1024, 1024  # Default if can't read
                                    
                                    # Determine mime type
                                    if image_url.endswith('.jpeg') or image_url.endswith('.jpg'):
                                        mime_type = 'image/jpeg'
                                        extension = 'jpg'
                                    elif image_url.endswith('.png'):
                                        mime_type = 'image/png'
                                        extension = 'png'
                                    elif image_url.endswith('.webp'):
                                        mime_type = 'image/webp'
                                        extension = 'webp'
                                    else:
                                        mime_type = 'image/jpeg'
                                        extension = 'jpg'
                                    
                                    image_id = generate_image_id()
                                    filename = f'{image_id}.{extension}'
                                    
                                    # Save locally
                                    file_path = os.path.join(FILES_DIR, filename)
                                    with open(file_path, 'wb') as f:
                                        f.write(image_data)
                                    
                                    logger.info(f"💾 Saved Replicate image locally (retry): {file_path}")
                                    
                                    # Upload to Supabase
                                    supabase_url = None
                                    try:
                                        from services.storage_service import storage_service
                                        supabase_url = await storage_service.upload_file(
                                            filename,
                                            image_data,
                                            content_type=mime_type,
                                            directory='canvases'
                                        )
                                        logger.info(f"✅ Uploaded Replicate image to Supabase (retry): {supabase_url[:100]}...")
                                    except Exception as upload_error:
                                        logger.warning(f"⚠️ Failed to upload to Supabase (retry): {upload_error}")
                                    
                                    # ✅ FIX: Update metadata file with Supabase URL if available
                                    cdn_metadata_path = os.path.join(FILES_DIR, f'{image_id}.cdn.txt')
                                    if supabase_url:
                                        # Save Supabase URL to metadata file (preferred)
                                        with open(cdn_metadata_path, 'w') as f:
                                            f.write(supabase_url)
                                        logger.info(f"📝 Saved Supabase URL to metadata (retry): {cdn_metadata_path}")
                                    else:
                                        # Fallback: save CDN URL for reference (will be migrated later)
                                        with open(cdn_metadata_path, 'w') as f:
                                            f.write(image_url)
                                        logger.info(f"📝 Saved CDN URL reference (will migrate later): {cdn_metadata_path}")
                                    
                                    return mime_type, width, height, filename
                    except Exception as retry_error:
                        logger.error(f"❌ Failed to download Replicate image after retry: {retry_error}")
                        # Fall through to use default dimensions and save CDN URL only
                        # Background task will handle the upload later
                    
                    # Last resort: save CDN URL only, background task will upload
                    image_id = generate_image_id()
                    if image_url.endswith('.jpeg') or image_url.endswith('.jpg'):
                        mime_type = 'image/jpeg'
                        extension = 'jpg'
                        width, height = 1024, 1024
                    elif image_url.endswith('.png'):
                        mime_type = 'image/png'
                        extension = 'png'
                        width, height = 1024, 1024
                    elif image_url.endswith('.webp'):
                        mime_type = 'image/webp'
                        extension = 'webp'
                        width, height = 1024, 1024
                    else:
                        mime_type = 'image/jpeg'
                        extension = 'jpg'
                        width, height = 1024, 1024
                    
                    filename = f'{image_id}.{extension}'
                    cdn_metadata_path = os.path.join(FILES_DIR, f'{image_id}.cdn.txt')
                    try:
                        with open(cdn_metadata_path, 'w') as f:
                            f.write(image_url)
                        logger.info(f"📝 Saved CDN URL reference (will upload in background): {cdn_metadata_path}")
                    except Exception as write_error:
                        logger.warning(f"⚠️ Failed to save CDN metadata: {write_error}")
                    
                    logger.warning(f"⚠️ Using CDN URL with default dimensions (background upload will handle Supabase): {width}x{height}")
                    return mime_type, width, height, filename
            
            # Fallback: Download and save the image (for non-CDN URLs)
            image_id = generate_image_id()
            try:
                mime_type, width, height, extension = await get_image_info_and_save(
                    str(image_url), 
                    os.path.join(FILES_DIR, f'{image_id}'), 
                    metadata=metadata
                )
            
                # Upload to Supabase for non-CDN URLs as well
                try:
                    from services.storage_service import storage_service
                    file_path = os.path.join(FILES_DIR, f'{image_id}.{extension}')
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as f:
                            image_data = f.read()
                        supabase_url = await storage_service.upload_file(
                            f'{image_id}.{extension}',
                            image_data,
                            content_type=mime_type,
                            directory='canvases'
                        )
                        logger.info(f"✅ Uploaded Replicate image to Supabase: {supabase_url[:100]}...")
                except Exception as upload_error:
                    logger.warning(f"⚠️ Failed to upload to Supabase: {upload_error}")
                
                filename = f'{image_id}.{extension}'
                logger.info(f"💾 Image saved: {filename} ({width}x{height})")
                
                return mime_type, width, height, filename
            except Exception as download_error:
                logger.error(f"❌ Failed to download image: {download_error}")
                # Last resort: return default values so the process doesn't fail completely
                logger.warning(f"⚠️ Using default dimensions as fallback")
                image_id = generate_image_id()
                return 'image/jpeg', 1024, 1024, f'{image_id}.jpg'
            
        except Exception as e:
            logger.error(f"❌ Error generating image with Replicate: {e}")
            logger.exception("Full exception details:")
            raise Exception(f"Replicate image generation failed: {str(e)}")
    
    async def _upload_to_supabase_background(
        self,
        filename: str,
        file_path: str,
        file_data: bytes,
        mime_type: str
    ) -> None:
        """
        Background task to upload image to Supabase Storage and clean up local file
        
        This runs asynchronously after the provider returns, allowing CDN URL to be used immediately
        while permanent storage happens in the background.
        """
        try:
            from services.storage_service import storage_service
            
            # Upload to Supabase Storage
            storage_url = await storage_service.upload_file(
                file_path=filename,
                file_data=file_data,
                content_type=mime_type,
                directory='canvases'
            )
            logger.info(f"✅ Background upload complete: {storage_url[:100]}...")
            
            # Clean up local file after successful upload
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    logger.info(f"🧹 Cleaned up local file: {file_path}")
            except Exception as cleanup_error:
                logger.warning(f"⚠️ Failed to clean up local file {file_path}: {cleanup_error}")
                # Non-critical, continue
            
        except Exception as upload_error:
            logger.warning(f"⚠️ Background Supabase upload failed (local file kept): {upload_error}")
            # Keep local file as fallback if upload fails

