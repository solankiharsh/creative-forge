import os
import logging
import base64
from typing import Dict, Any
from openai import OpenAI
from services.config_service import config_service

logger = logging.getLogger(__name__)

def generate_simple_image(visual_description: str, aspect_ratio: str) -> Dict[str, Any]:
    """
    Simple text-to-image generation using OpenAI DALL-E
    
    Args:
        input_text: Text containing image description and optionally aspect ratio
                   Example: "A sunset over mountains, aspect_ratio: 16:9"
                   
    Returns:
        Dict containing base64 image data and metadata
    """
    
    # System prompt for image generation
    system_prompt = """
    You are an AI image generator. Your task is to create high-quality images based on text descriptions.
    Focus on creating visually appealing, detailed, and accurate representations of the requested content.
    If an aspect ratio is specified, respect it. If not specified, use 1:1 (square) format.
    """
    
    # User prompt processing
    user_prompt = f"""
    Generate an image based on this description: {visual_description}
    
    Extract the image description and aspect ratio (if specified) from the input.
    Create a detailed, high-quality image that matches the description.
    """
    
    try:
        
        # Get OpenAI configuration
        config = config_service.app_config.get('openai', {})
        api_key = config.get("api_key", "")
        base_url = config.get("url", "")
        
        if not api_key:
            raise ValueError("OpenAI API key is not configured")
        
        # Create OpenAI client
        client = OpenAI(
            api_key=api_key,
            base_url=base_url if base_url else None
        )
        
        # Map aspect ratio to DALL-E 3 sizes
        size_map = {
            "1:1": "1024x1024",
            "16:9": "1792x1024", 
            "9:16": "1024x1792"
        }
        size = size_map.get(aspect_ratio, "1024x1024")
        
        
        # Generate image with DALL-E 3
        response = client.images.generate(
            model="dall-e-3",
            prompt=visual_description,
            n=1,
            size=size,
            quality="standard",
            style="vivid",
            response_format="b64_json"  # Request base64 format directly
        )
        
        if not response.data or len(response.data) == 0:
            raise Exception("No image data returned from OpenAI")
        
        # Get base64 image data
        image_b64 = response.data[0].b64_json
        
        if not image_b64:
            raise Exception("No base64 image data in response")
        
        logger.info(f"Successfully generated image (base64 length: {len(image_b64)})")
        
        return {
            "success": True,
            "base64": f"data:image/png;base64,{image_b64}",
            "description": visual_description,
            "aspect_ratio": aspect_ratio,
            "size": size,
            "model": "dall-e-3",
            "message": "Image generated successfully"
        }
        
    except Exception as e:
        logger.error(f"Error generating image: {e}")
        return {
            "success": False,
            "error": str(e),
            "description": visual_description,
            "message": f"Failed to generate image: {str(e)}"
        }



