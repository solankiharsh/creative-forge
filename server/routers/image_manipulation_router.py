"""
Image Manipulation Router
Provides API endpoints for image manipulation operations using Freepik API
"""

import logging
from fastapi import APIRouter, HTTPException, status

from services.freepik_unified_service import freepik_unified_service
from models.image_manipulation_model import (
    RemoveBackgroundRequest,
    RemoveBackgroundResponse,
    UpscaleRequest,
    UpscaleResponse,
    ExpandRequest,
    ExpandResponse,
)

from utils.logger_config import logger
router = APIRouter(prefix="/api/image-manipulation", tags=["image-manipulation"])

# API Endpoints
@router.post("/remove-background", response_model=RemoveBackgroundResponse)
async def remove_background(request: RemoveBackgroundRequest):
    """
    Remove background from an image using Freepik API
    """
    try:
        logger.info(f"Remove background request received for image: {request.image_url[:50]}...")
        
        # Validate input
        if not request.image_url or request.image_url.strip() == "":
            logger.error("Empty image URL provided")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Image URL is required"
            )
        
        result_url = await freepik_unified_service.remove_background(request.image_url)
        
        return RemoveBackgroundResponse(
            success=True,
            result_url=result_url
        )
        
    except ValueError as e:
        logger.error(f"Validation error in remove background endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error in remove background endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove background: {str(e)}"
        )

@router.post("/upscale", response_model=UpscaleResponse)
async def upscale_image(request: UpscaleRequest):
    """
    Upscale an image using Freepik API
    """
    try:
        logger.info(f"Upscale request received with scale factor: {request.scale_factor}")
        
        # Validate input
        if not request.image_data or request.image_data.strip() == "":
            logger.error("Empty image data provided")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Image data is required"
            )
        
        result_url = await freepik_unified_service.upscale_image(
            image_data=request.image_data,
            scale_factor=request.scale_factor,
            optimized_for=request.optimized_for,
            creativity=request.creativity
        )
        
        return UpscaleResponse(
            success=True,
            result_url=result_url
        )
        
    except ValueError as e:
        logger.error(f"Validation error in upscale endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error in upscale endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upscale image: {str(e)}"
        )

@router.post("/expand", response_model=ExpandResponse)
async def expand_image(request: ExpandRequest):
    """
    Expand image boundaries using Freepik API
    """
    try:
        logger.info(f"Expand request received: left={request.left}, right={request.right}, top={request.top}, bottom={request.bottom}")
        
        # Validate input
        if not request.image_data or request.image_data.strip() == "":
            logger.error("Empty image data provided")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Image data is required"
            )
        
        result_url = await freepik_unified_service.expand_image(
            image_data=request.image_data,
            left=request.left,
            right=request.right,
            top=request.top,
            bottom=request.bottom,
            prompt=request.prompt
        )
        
        return ExpandResponse(
            success=True,
            result_url=result_url
        )
        
    except ValueError as e:
        logger.error(f"Validation error in expand endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error in expand endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to expand image: {str(e)}"
        )

@router.get("/health")
async def health_check():
    """
    Health check endpoint for image manipulation service
    """
    return {
        "status": "healthy",
        "service": "image-manipulation",
        "freepik_configured": freepik_unified_service.is_configured()
    }
