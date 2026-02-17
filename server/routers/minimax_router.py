"""
Minimax Video Generation Router

Provides direct API access to Minimax Video-01 video generation via Replicate.
Requires X-API-Key header when CREATIVE_FORGE_API_KEY is set in env.
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from utils.prompt_validation import validate_prompt as _validate_prompt
from tools.video_generation.video_generation_core import generate_video_with_provider
from utils.logger_config import logger
from utils.api_auth import verify_api_key, check_rate_limit, VIDEO_RATE_LIMIT, VIDEO_BURST_LIMIT

router = APIRouter(prefix="/api/minimax", tags=["minimax"])


class MinimaxVideoRequest(BaseModel):
    """Request model for Minimax video generation"""
    prompt: str = Field(..., min_length=1, max_length=2000, description="Video generation prompt")
    prompt_optimizer: bool = Field(True, description="Enable prompt optimization for better video quality")
    canvas_id: Optional[str] = Field(None, max_length=256, description="Canvas ID for adding video to canvas")
    session_id: Optional[str] = Field(None, max_length=256, description="Session ID for WebSocket notifications")

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        return _validate_prompt(v, "prompt", max_length=2000)


class MinimaxVideoResponse(BaseModel):
    """Response model for Minimax video generation"""
    success: bool
    message: str
    video_url: Optional[str] = None


@router.post("/generate", response_model=MinimaxVideoResponse)
async def generate_minimax_video(
    request: MinimaxVideoRequest,
    req: Request,
    _: None = Depends(verify_api_key),
):
    """
    Generate video using Minimax Video-01 via Replicate
    
    This endpoint provides direct programmatic access to video generation.
    The generated video will be saved locally and optionally added to a canvas.
    
    Args:
        request: MinimaxVideoRequest containing prompt and options
        
    Returns:
        MinimaxVideoResponse with generation status and message
        
    Raises:
        HTTPException: If video generation fails
    """
    check_rate_limit(req, VIDEO_RATE_LIMIT, burst_limit=VIDEO_BURST_LIMIT)
    try:
        logger.info(f"🎬 Direct API: Generating Minimax video, prompt_len={len(request.prompt)}")
        
        # Prepare configuration context
        config = {
            'configurable': {
                'canvas_id': request.canvas_id or '',
                'session_id': request.session_id or '',
                'model_info': {},
                'tool_list': [],
                'tool_call_id': 'direct_api',
            }
        }
        
        # Generate video
        result = await generate_video_with_provider(
            prompt=request.prompt,
            resolution="720p",
            duration=5,
            aspect_ratio="16:9",
            model="minimax/video-01",
            tool_call_id="direct_api",
            config=config,
            input_images=None,
            camera_fixed=True,
            prompt_optimizer=request.prompt_optimizer,
        )
        
        logger.info(f"✅ Direct API: Minimax video generation completed")
        
        return MinimaxVideoResponse(
            success=True,
            message=result,
            video_url=None  # Video URL will be in canvas or returned via WebSocket
        )
        
    except Exception as e:
        logger.error(f"❌ Direct API: Minimax video generation failed: {e}")
        logger.exception("Full exception details:")
        raise HTTPException(
            status_code=500,
            detail=f"Video generation failed: {str(e)}"
        )


@router.get("/health")
async def health_check():
    """
    Health check endpoint for Minimax video generation service
    
    Returns:
        dict: Service health status
    """
    return {
        "status": "healthy",
        "service": "minimax-video-generation",
        "model": "minimax/video-01",
        "provider": "replicate"
    }
