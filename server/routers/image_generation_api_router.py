"""
Image Generation API Router
Public API endpoint for programmatic image generation.
Requires X-API-Key header when CREATIVE_FORGE_API_KEY is set in env.
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from tools.utils.image_generation_core import generate_image_with_provider
from utils.logger_config import logger
from utils.api_auth import verify_api_key, check_rate_limit, IMAGE_RATE_LIMIT, IMAGE_BURST_LIMIT

router = APIRouter(prefix="/api/image-generation", tags=["image-generation"])


from utils.prompt_validation import validate_prompt as _validate_prompt

class ImageGenerationRequest(BaseModel):
    """Request model for image generation"""
    prompt: str = Field(..., min_length=1, max_length=2000, description="Image generation prompt describing what you want to see")
    provider: str = Field(..., description="Provider to use (openai, google, freepik, replicate)")
    model: str = Field(..., description="Model identifier (e.g., 'google/imagen-4', 'openai/gpt-image-1')")
    aspect_ratio: str = Field(default="1:1", description="Aspect ratio: 1:1, 16:9, 4:3, 3:4, 9:16")
    canvas_id: Optional[str] = Field(None, max_length=256, description="Canvas ID to add generated image to")
    session_id: Optional[str] = Field(None, max_length=256, description="Session ID for WebSocket notifications")
    input_images: Optional[List[str]] = Field(None, description="Optional reference images")
    safety_filter_level: Optional[str] = Field(None, description="Safety filter level (for supported models)")
    negative_prompt: Optional[str] = Field(None, max_length=2000, description="Negative prompt (for supported models)")
    style: Optional[str] = Field(None, description="Style parameter (for supported models)")

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        return _validate_prompt(v, "prompt", max_length=2000)


class ImageGenerationResponse(BaseModel):
    """Response model for image generation"""
    success: bool
    message: str
    image_url: Optional[str] = None  # Absolute URL to the generated image (Supabase CDN or /api/file/...), use in your app
    canvas_id: Optional[str] = None


@router.post("/generate", response_model=ImageGenerationResponse)
async def generate_image(
    request: ImageGenerationRequest,
    req: Request,
    _: None = Depends(verify_api_key),
):
    """
    Generate an image using the specified provider and model.
    
    Returns an absolute **image_url** (CDN-style) that you can use directly in your application:
    - Supabase public URL when configured (e.g. https://xxx.supabase.co/storage/.../image.jpg)
    - Or absolute API URL (e.g. https://your-api.com/api/file/image.jpg) when using local storage
    
    **Supported Providers & Models:**
    
    - **OpenAI**: `openai/gpt-image-1`
    - **Google**: `google/imagen-4`, `google/imagen-4-fast`, `google/imagen-3`
    - **Freepik**: `freepik/seedream-v4`, `freepik/imagen3`, `freepik/gemini-2-5-flash`
    - **Replicate**: `google/imagen-4`, `google/imagen-3`, `nano-banana`, `seedream-4`, etc.
    
    **Example Request:**
    ```json
    {
        "prompt": "A serene mountain landscape at sunset",
        "provider": "freepik",
        "model": "freepik/gemini-2-5-flash",
        "aspect_ratio": "16:9"
    }
    ```
    (Freepik works without extra setup. Google needs GOOGLE_API_KEY, Replicate needs REPLICATE_API_KEY.)
    """
    check_rate_limit(req, IMAGE_RATE_LIMIT, burst_limit=IMAGE_BURST_LIMIT)
    try:
        logger.info(f"🎨 API: Generating image with {request.provider}/{request.model}, prompt_len={len(request.prompt)}")
        
        # Build kwargs for provider-specific parameters
        kwargs = {}
        if request.safety_filter_level:
            kwargs['safety_filter_level'] = request.safety_filter_level
        if request.negative_prompt:
            kwargs['negative_prompt'] = request.negative_prompt
        if request.style:
            kwargs['style'] = request.style
        
        # Generate image (return_image_url=True for public API - coworker needs direct URL)
        result = await generate_image_with_provider(
            canvas_id=request.canvas_id or '',
            session_id=request.session_id or '',
            provider=request.provider,
            model=request.model,
            prompt=request.prompt,
            aspect_ratio=request.aspect_ratio,
            input_images=request.input_images,
            return_image_url=True,
            **kwargs
        )
        
        message, image_url = result
        logger.info(f"✅ API: Image generation completed")
        
        # Ensure image_url is absolute (CDN-style) so coworker can use it from any app
        if image_url and image_url.startswith("/"):
            base = str(req.base_url).rstrip("/")
            image_url = f"{base}{image_url}"
        
        return ImageGenerationResponse(
            success=True,
            message=message,
            image_url=image_url,
            canvas_id=request.canvas_id
        )
        
    except ValueError as e:
        logger.error(f"❌ API: Invalid parameters: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"❌ API: Image generation failed: {e}")
        logger.exception("Full exception details:")
        raise HTTPException(
            status_code=500,
            detail=f"Image generation failed: {str(e)}"
        )


@router.get("/health")
async def health_check():
    """Health check endpoint for image generation API"""
    return {
        "status": "healthy",
        "service": "image-generation",
        "supported_providers": ["openai", "google", "freepik", "replicate"]
    }


@router.get("/models")
async def list_models():
    """List available image generation models"""
    return {
        "openai": [
            {"id": "openai/gpt-image-1", "name": "GPT Image 1", "description": "OpenAI's image generation model"}
        ],
        "google": [
            {"id": "google/imagen-4", "name": "Imagen 4", "description": "High-quality image generation"},
            {"id": "google/imagen-4-fast", "name": "Imagen 4 Fast", "description": "Faster image generation"},
            {"id": "google/imagen-3", "name": "Imagen 3", "description": "Previous generation model"}
        ],
        "freepik": [
            {"id": "freepik/seedream-v4", "name": "Seedream V4", "description": "Advanced image generation"},
            {"id": "freepik/imagen3", "name": "Imagen 3 (Freepik)", "description": "Imagen 3 via Freepik"},
            {"id": "freepik/gemini-2-5-flash", "name": "Gemini 2.5 Flash", "description": "Fast generation"}
        ],
        "replicate": [
            {"id": "google/imagen-4", "name": "Imagen 4 (Replicate)", "description": "Via Replicate API"},
            {"id": "google/imagen-3", "name": "Imagen 3 (Replicate)", "description": "Via Replicate API"},
            {"id": "nano-banana", "name": "Nano Banana", "description": "Creative image generation"},
            {"id": "seedream-4", "name": "Seedream 4", "description": "Advanced image generation"}
        ]
    }
