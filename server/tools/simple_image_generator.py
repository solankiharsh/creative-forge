import os
import logging
import base64
import asyncio
from typing import Dict, Any
import httpx
from tools.utils.image_utils import get_image_info_and_save, generate_image_id
from services.config_service import FILES_DIR
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# Google Imagen API Configuration from environment
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GOOGLE_API_URL = os.getenv("GOOGLE_API_URL", "https://generativelanguage.googleapis.com/v1beta/models/imagen-4.0-generate-preview-06-06:predict")

async def generate_simple_image(visual_description: str, aspect_ratio: str) -> Dict[str, Any]:
    """
    Simple text-to-image generation using Google Imagen-4.0 via environment variables
    
    Args:
        visual_description: Text containing image description
        aspect_ratio: Image aspect ratio (e.g., "1:1", "16:9", "9:16")
                   
    Returns:
        Dict containing base64 image data and metadata
    """
    
    # Check for required environment variables
    if not GOOGLE_API_KEY:
        error_msg = "GOOGLE_API_KEY not found in environment variables. Please set it in your .env file."
        logger.error(error_msg)
        return {
            "success": False,
            "error": error_msg,
            "description": visual_description,
            "message": f"Failed to generate image: {error_msg}"
        }
    
    try:
        # Map aspect ratio to Google's expected format
        aspect_ratio_map = {
            "1:1": "1:1",
            "16:9": "16:9", 
            "9:16": "9:16",
            "4:3": "4:3",
            "3:4": "3:4"
        }
        
        mapped_aspect_ratio = aspect_ratio_map.get(aspect_ratio, "1:1")
        
        # Prepare payload for Google Imagen API

        extra_prompt = """
                UNIVERSAL POSITIONING RULE:

                NO EXCEPTIONS. If it's visible and focused, it stays below 60%.

                FRAMING: Wide shot with everything compressed into bottom portion.

                THIS APPLIES TO:
                - Every object (coins, bars, money)
                - Every human element (hands, heads, full bodies)
                - Every prop (scales, safes, containers)
                - Every environmental detail
                - Every shadow and reflection
                """
        # extra_prompt = ""
                
        payload = {
            "instances": [{"prompt": extra_prompt+visual_description}],
            "parameters": {
                "sampleCount": 1,
                "aspectRatio": mapped_aspect_ratio,
            },
        }
        
        # Prepare headers
        headers = {
            "x-goog-api-key": GOOGLE_API_KEY,
            "Content-Type": "application/json"
        }
        
        # Add API key to URL
        url = f"{GOOGLE_API_URL}?key={GOOGLE_API_KEY}"
        
        logger.info(f"🌐 Calling Google Imagen-4.0 API for aspect ratio: {mapped_aspect_ratio}")
        
        # Make async API call
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            
            if response.status_code != 200:
                error_text = response.text
                error_msg = f"Google API error - HTTP {response.status_code}: {error_text}"
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg,
                    "description": visual_description,
                    "message": f"Failed to generate image: {error_msg}"
                }
            
            # Parse the response
            json_data = response.json()
            logger.info("📡 Google API response received")
            
            # Debug: Log response structure
            logger.debug(f"Google API response keys: {json_data.keys() if json_data else 'None'}")
            logger.debug(f"Predictions count: {len(json_data.get('predictions', [])) if json_data else 0}")
            
            # Extract image data from Google's response format
            if 'predictions' in json_data and len(json_data['predictions']) > 0:
                prediction = json_data['predictions'][0]
                
                # Google Imagen 4 returns base64 encoded images
                if 'bytesBase64Encoded' in prediction:
                    image_b64 = prediction['bytesBase64Encoded']
                    
                    # Generate unique image ID and save the file
                    image_id = generate_image_id()
                    mime_type, width, height, extension = await get_image_info_and_save(
                        image_b64,
                        os.path.join(FILES_DIR, f'{image_id}'),
                        is_b64=True,
                    )
                    
                    filename = f'{image_id}.{extension}'
                    
                    logger.info(f"✅ Successfully generated image with Imagen-4.0 (file: {filename}, size: {width}x{height})")
                    
                    return {
                        "success": True,
                        "base64": f"data:{mime_type};base64,{image_b64}",
                        "description": visual_description,
                        "aspect_ratio": aspect_ratio,
                        "size": f"{width}x{height}",
                        "model": "imagen-4.0-generate-preview-06-06",
                        "filename": filename,
                        "message": "Image generated successfully with Google Imagen-4.0"
                    }
                else:
                    error_msg = "No image data found in Google API response"
                    logger.error(error_msg)
                    return {
                        "success": False,
                        "error": error_msg,
                        "description": visual_description,
                        "message": f"Failed to generate image: {error_msg}"
                    }
            else:
                error_msg = "No predictions found in Google API response"
                logger.error(error_msg)
                # Log full response for debugging
                logger.error(f"Full Google API response: {json_data}")
                logger.error(f"Visual description used: {visual_description[:200]}...")
                return {
                    "success": False,
                    "error": error_msg,
                    "description": visual_description,
                    "message": f"Failed to generate image: {error_msg}",
                    "debug_response": json_data  # Include for debugging
                }
        
    except Exception as e:
        error_msg = f"Error generating image with Imagen-4.0: {str(e)}"
        logger.error(error_msg)
        return {
            "success": False,
            "error": str(e),
            "description": visual_description,
            "message": error_msg
        }



