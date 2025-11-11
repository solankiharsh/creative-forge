"""
Internal Tools Router
Provides direct access to tool functions without cloud dependencies
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, HTTPException

# Import the tools directly (only the working ones)
from tools.generate_image_by_flux_1_1_pro_creativeforge import generate_image_by_flux_1_1_pro
from tools.generate_image_by_ideogram3_bal_creativeforge import generate_image_by_ideogram3_bal_creativeforge
from tools.generate_image_by_imagen_4_creativeforge import generate_image_by_imagen_4_creativeforge
from tools.generate_image_by_gpt_image_1_creativeforge import generate_image_by_gpt_image_1_creativeforge
from tools.intelligent_headline_tool import enhanced_intelligent_headline_tool
from models.internal_tools_model import (
    ImageGenerationRequest,
    ImageGenerationResponse,
    HeadlineGenerationRequest,
    HeadlineGenerationResponse,
)

from utils.logger_config import logger
router = APIRouter(prefix="/api/internal-tools", tags=["internal-tools"])

# Image Generation Endpoints
@router.post("/generate-image/flux-1-1-pro", response_model=ImageGenerationResponse)
async def generate_image_flux_1_1_pro(request: ImageGenerationRequest):
    """Generate image using Flux 1.1 Pro"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_flux_1_1_pro_creativeforge(
            prompt=request.prompt,
            aspect_ratio=request.aspect_ratio,
            config=config,
            tool_call_id="internal-call"
        )
        
        return ImageGenerationResponse(
            success=True,
            image_url=result
        )
    except Exception as e:
        logger.error(f"Error generating image with Flux 1.1 Pro: {e}")
        return ImageGenerationResponse(
            success=False,
            error=str(e)
        )

@router.post("/generate-image/ideogram3", response_model=ImageGenerationResponse)
async def generate_image_ideogram3(request: ImageGenerationRequest):
    """Generate image using Ideogram 3 via Jaaz"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_ideogram3_bal_creativeforge(
            prompt=request.prompt,
            aspect_ratio=request.aspect_ratio,
            config=config,
            tool_call_id="internal-call"
        )
        
        return ImageGenerationResponse(
            success=True,
            image_url=result
        )
    except Exception as e:
        logger.error(f"Error generating image with Ideogram 3: {e}")
        return ImageGenerationResponse(
            success=False,
            error=str(e)
        )

@router.post("/generate-image/imagen-4-jaaz", response_model=ImageGenerationResponse)
async def generate_image_imagen_4_jaaz(request: ImageGenerationRequest):
    """Generate image using Imagen 4 via Jaaz"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_imagen_4_creativeforge(
            prompt=request.prompt,
            aspect_ratio=request.aspect_ratio,
            config=config,
            tool_call_id="internal-call"
        )
        
        return ImageGenerationResponse(
            success=True,
            image_url=result
        )
    except Exception as e:
        logger.error(f"Error generating image with Imagen 4 Jaaz: {e}")
        return ImageGenerationResponse(
            success=False,
            error=str(e)
        )

@router.post("/generate-image/gpt-image-1", response_model=ImageGenerationResponse)
async def generate_image_gpt_image_1(request: ImageGenerationRequest):
    """Generate image using GPT Image 1 via Jaaz"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_gpt_image_1_creativeforge(
            prompt=request.prompt,
            aspect_ratio=request.aspect_ratio,
            config=config,
            tool_call_id="internal-call"
        )
        
        return ImageGenerationResponse(
            success=True,
            image_url=result
        )
    except Exception as e:
        logger.error(f"Error generating image with GPT Image 1: {e}")
        return ImageGenerationResponse(
            success=False,
            error=str(e)
        )

# Headline Generation Endpoints
@router.post("/generate-headlines/intelligent", response_model=HeadlineGenerationResponse)
async def generate_intelligent_headlines(request: HeadlineGenerationRequest):
    """Generate intelligent headlines using enhanced synthesis methodology"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await enhanced_intelligent_headline_tool(
            campaign_objective=request.campaign_objective,
            unique_selling_proposition=request.unique_selling_proposition,
            brand_tone=request.brand_tone,
            target_audience=request.target_audience,
            competitive_context=request.competitive_context,
            synthesis_approach=request.synthesis_approach,
            config=config,
            tool_call_id="internal-call"
        )
        
        return HeadlineGenerationResponse(
            success=True,
            headlines=result.get("headlines", []),
            method=result.get("method", ""),
            quality_score=result.get("quality_score", 0.0),
            error=result.get("error")
        )
    except Exception as e:
        logger.error(f"Error generating intelligent headlines: {e}")
        return HeadlineGenerationResponse(
            success=False,
            error=str(e)
        )

# List available tools
@router.get("/list")
async def list_available_tools():
    """List all available internal tools"""
    return {
        "image_generation": [
            # "flux-1-1-pro",
            # "ideogram3",
            "imagen-4-jaaz",
            "gpt-image-1"
        ],
        "headline_generation": [
            "intelligent",
            # "scroll-stopping"
        ]
    }
