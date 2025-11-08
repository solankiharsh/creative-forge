"""
Gemini Image Provider
Implements image generation using Google's Gemini 2.5 Flash Image (Nano Banana)
Supports up to 3 input images for image-to-image generation
"""

import os
import base64
from typing import Optional, Any, Dict, List
from .image_base_provider import ImageProviderBase
from ..utils.image_utils import get_image_info_and_save, generate_image_id
from services.config_service import FILES_DIR
from utils.logger_config import logger


class GeminiImageProvider(ImageProviderBase):
    """
    Gemini 2.5 Flash Image generation provider (Nano Banana)
    
    Features:
    - Supports up to 3 input images per prompt
    - Each image max 7 MB
    - Can output up to 10 images per prompt
    - Supports various aspect ratios (1:1, 16:9, 9:16)
    - Image-to-image transformation
    - Style consistency across images
    """

    async def generate(
        self,
        prompt: str,
        model: str,
        aspect_ratio: str = "1:1",
        input_images: Optional[list[str]] = None,
        **kwargs: Any,
    ) -> tuple[str, int, int, str]:
        """
        Generate image using Gemini 2.5 Flash Image API

        Args:
            prompt: Text description
            model: Model name (gemini-2.5-flash-image-preview)
            aspect_ratio: Image aspect ratio
            input_images: Optional list of input images (max 3)
            
        Returns:
            tuple[str, int, int, str]: (mime_type, width, height, filename)
        """
        try:
            import google.generativeai as genai
        except ImportError:
            raise Exception(
                "google.generativeai not available. "
                "Server must run in Poetry environment. Use: poetry run python main.py"
            )

        # Get API key
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable not set")

        genai.configure(api_key=api_key)

        # Map aspect ratio to generation config
        aspect_ratio_map = {
            "1:1": "1:1",
            "16:9": "16:9",
            "9:16": "9:16",
            "4:3": "4:3",
            "3:4": "3:4",
        }
        
        gemini_aspect_ratio = aspect_ratio_map.get(aspect_ratio, "1:1")

        # Prepare generation config
        generation_config = {
            "temperature": kwargs.get("temperature", 1.0),
            "top_p": kwargs.get("top_p", 0.95),
            "top_k": kwargs.get("top_k", 40),
            "max_output_tokens": 8192,
            "response_mime_type": "text/plain",
        }

        # Initialize model
        model_instance = genai.GenerativeModel(
            model_name=model,
            generation_config=generation_config,
        )

        # Prepare content for generation
        content_parts = []

        # Add input images if provided (max 3)
        if input_images and len(input_images) > 0:
            num_images = min(len(input_images), 3)  # Max 3 images
            logger.info(f"🖼️  Using {num_images} input images for Gemini generation")
            # Log image types without showing full base64 data
            logger.info(f"📊 Input images: {[('data URL' if img.startswith('data:') else f'file: {img[:30]}...') for img in input_images]}")
            
            for i, image_data in enumerate(input_images[:3]):
                try:
                    # Handle base64 data URLs
                    if image_data.startswith('data:image/'):
                        # Extract mime type and base64 data
                        mime_part, base64_data = image_data.split(',', 1)
                        mime_type = mime_part.split(':')[1].split(';')[0]
                        
                        # Decode base64
                        image_bytes = base64.b64decode(base64_data)
                        logger.info(f"✅ Image {i+1}: {mime_type}, size: {len(image_bytes)} bytes")
                        
                        # Add to content
                        content_parts.append({
                            "mime_type": mime_type,
                            "data": base64.b64encode(image_bytes).decode('utf-8')
                        })
                        logger.info(f"✅ Added image {i+1} to content_parts")
                    else:
                        # It's a file path
                        file_path = os.path.join(FILES_DIR, image_data)
                        if not os.path.exists(file_path):
                            logger.warning(f"Input image not found: {file_path}")
                            continue
                        
                        # Read and encode image
                        with open(file_path, 'rb') as f:
                            image_bytes = f.read()
                        
                        # Determine mime type from extension
                        ext = os.path.splitext(image_data)[1].lower()
                        mime_map = {
                            '.png': 'image/png',
                            '.jpg': 'image/jpeg',
                            '.jpeg': 'image/jpeg',
                            '.webp': 'image/webp',
                        }
                        mime_type = mime_map.get(ext, 'image/jpeg')
                        
                        content_parts.append({
                            "mime_type": mime_type,
                            "data": base64.b64encode(image_bytes).decode('utf-8')
                        })
                    
                    logger.info(f"  ✅ Added input image {i+1}/{num_images}")
                    
                except Exception as e:
                    logger.error(f"  ❌ Failed to process input image {i+1}: {e}")
                    continue

        # Add text prompt
        content_parts.append(prompt)

        num_images_in_content = len([p for p in content_parts if isinstance(p, dict)])
        logger.info(f"🎨 Generating with Gemini 2.5 Flash Image (Nano Banana)")
        logger.info(f"   Prompt: {prompt[:100]}...")
        logger.info(f"   Aspect Ratio: {gemini_aspect_ratio}")
        logger.info(f"   Input Images: {num_images_in_content}")
        logger.info(f"   Content parts structure: {len(content_parts)} parts total ({num_images_in_content} images + text)")

        # Generate image
        try:
            logger.info(f"📤 Sending to Gemini API with {num_images_in_content} reference image(s)...")
            response = model_instance.generate_content(content_parts)
            
            logger.info(f"✅ Gemini generation complete")
            logger.info(f"   Response type: {type(response)}")
            logger.info(f"   Response attributes: {[attr for attr in dir(response) if not attr.startswith('_')]}")
            
            # Gemini 2.5 Flash Image returns image data in parts[0].inline_data
            # NOT as text like text-generation models
            if not response.parts:
                raise Exception("Gemini returned no parts in response")
            
            logger.info(f"   Parts count: {len(response.parts)}")
            
            # Log details about ALL parts to find which one has the image
            for i, part in enumerate(response.parts):
                logger.info(f"   Part {i}: type={type(part)}, has_inline_data={hasattr(part, 'inline_data')}")
                if hasattr(part, 'inline_data') and part.inline_data:
                    if hasattr(part.inline_data, 'data'):
                        data_len = len(part.inline_data.data) if part.inline_data.data else 0
                        logger.info(f"      inline_data: mime_type='{part.inline_data.mime_type if hasattr(part.inline_data, 'mime_type') else ''}', data_length={data_len}")
                if hasattr(part, 'text') and part.text:
                    logger.info(f"      text: {len(part.text)} chars")
            
            # Find the part with actual image data (non-zero bytes)
            image_part = None
            for part in response.parts:
                if hasattr(part, 'inline_data') and part.inline_data:
                    if hasattr(part.inline_data, 'data') and part.inline_data.data and len(part.inline_data.data) > 0:
                        image_part = part
                        logger.info(f"   ✅ Found image data in part with {len(part.inline_data.data)} bytes")
                        break
            
            if not image_part:
                # Check if Gemini returned text instead of image (usually means input image failed)
                if hasattr(response, 'text') and response.text:
                    error_text = response.text.strip()
                    
                    # Enhanced logging for text responses
                    logger.error("=" * 80)
                    logger.error("⚠️ GEMINI RETURNED TEXT INSTEAD OF IMAGE")
                    logger.error("=" * 80)
                    logger.error(f"Full text response ({len(error_text)} chars):")
                    logger.error(f"{error_text}")
                    logger.error("=" * 80)
                    logger.error("This usually indicates:")
                    logger.error("  1. Input image could not be processed")
                    logger.error("  2. API returned a text explanation instead of image")
                    logger.error("  3. Content policy violation (text response instead of image)")
                    logger.error("=" * 80)
                    
                    # Check if this is an error message
                    if any(keyword in error_text.lower() for keyword in ['error', 'failed', 'cannot', "can't", 'unable', 'invalid']):
                        raise Exception(f"Gemini API error: {error_text[:200]}")
                    else:
                        # If it's just a text response (like "Got it! I will remove..."), it means the model couldn't process the input image
                        raise Exception(
                            f"Gemini returned text instead of generating an image. "
                            f"This usually means the input image could not be processed. "
                            f"Response: {error_text[:200]}..."
                        )
                else:
                    logger.error("=" * 80)
                    logger.error("⚠️ GEMINI RETURNED NO IMAGE DATA")
                    logger.error("=" * 80)
                    logger.error("Response had no inline_data and no text content")
                    logger.error(f"Response parts: {len(response.parts) if hasattr(response, 'parts') else 'N/A'}")
                    logger.error("=" * 80)
                    raise Exception("No image data found in Gemini response. The API may have failed silently.")
            
            # Get the image data from the found image part
            inline_data = image_part.inline_data
            mime_type = inline_data.mime_type
            image_data = inline_data.data
            
            logger.info(f"   Retrieved image: {mime_type}, data type: {type(image_data)}, length: {len(image_data)} bytes")
            
            # Gemini returns RAW binary image data, not base64
            # PNG files start with: \x89PNG\r\n\x1a\n
            # JPEG files start with: \xff\xd8\xff
            if isinstance(image_data, bytes):
                # Check if it's already raw image data (PNG/JPEG magic bytes)
                is_png = image_data[:8] == b'\x89PNG\r\n\x1a\n'
                is_jpeg = image_data[:3] == b'\xff\xd8\xff'
                
                if is_png or is_jpeg:
                    logger.info(f"   ✅ Data is raw {'PNG' if is_png else 'JPEG'} image: {len(image_data)} bytes")
                    image_bytes = image_data
                else:
                    # Maybe it's base64? Try decoding
                    try:
                        decoded = base64.b64decode(image_data)
                        logger.info(f"   Decoded base64 bytes: {len(image_data)} -> {len(decoded)} bytes")
                        image_bytes = decoded
                    except Exception:
                        logger.info(f"   Using data as-is: {len(image_data)} bytes")
                        image_bytes = image_data
            elif isinstance(image_data, str):
                logger.info("   Decoding base64 string to bytes")
                image_bytes = base64.b64decode(image_data)
            else:
                raise Exception(f"Unexpected data type from Gemini: {type(image_data)}")
            
            # Determine file extension from mime type
            extension_map = {
                'image/png': 'png',
                'image/jpeg': 'jpg',
                'image/jpg': 'jpg',
                'image/webp': 'webp',
            }
            extension = extension_map.get(mime_type, 'png')
            
            # Generate filename and save directly
            image_id = generate_image_id()
            filename = f'{image_id}.{extension}'
            file_path = os.path.join(FILES_DIR, filename)
            
            # Write image bytes directly to file (local backup)
            logger.info(f"   Writing {len(image_bytes)} bytes to {file_path}")
            with open(file_path, 'wb') as f:
                f.write(image_bytes)
            
            # Get image dimensions
            from PIL import Image
            with Image.open(file_path) as img:
                width, height = img.size
            
            logger.info(f"✅ Image saved locally: {filename} ({width}x{height})")
            
            # 🎯 Upload to Supabase Storage (primary storage)
            try:
                from services.storage_service import storage_service
                storage_url = await storage_service.upload_file(
                    filename,
                    image_bytes,
                    content_type=mime_type,
                    directory='canvases'
                )
                logger.info(f"✅ Uploaded to Supabase Storage: {storage_url}")
            except Exception as e:
                logger.warning(f"⚠️ Supabase Storage upload failed (using local): {e}")
                # Continue with local storage as fallback
            
            return mime_type, width, height, filename

        except Exception as e:
            logger.error(f'❌ Gemini generation error: {e}')
            logger.exception("Full traceback:")
            raise Exception(f'Gemini 2.5 Flash Image generation failed: {str(e)}')

