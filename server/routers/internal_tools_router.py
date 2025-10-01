"""
Internal Tools Router
Provides direct access to tool functions without cloud dependencies
"""

import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

# Import the tools directly (only the working ones)
from tools.generate_image_by_flux_1_1_pro_jaaz import generate_image_by_flux_1_1_pro
from tools.generate_image_by_recraft_v3_jaaz import generate_image_by_recraft_v3_jaaz
from tools.generate_image_by_recraft_v3_replicate import generate_image_by_recraft_v3_replicate
from tools.generate_image_by_flux_kontext_pro_replicate import generate_image_by_flux_kontext_pro_replicate
from tools.generate_image_by_flux_kontext_max_replicate import generate_image_by_flux_kontext_max_replicate
from tools.generate_image_by_imagen_4_replicate import generate_image_by_imagen_4_replicate
from tools.generate_image_by_doubao_seedream_3_volces import generate_image_by_doubao_seedream_3_volces
from tools.generate_image_by_ideogram3_bal_jaaz import generate_image_by_ideogram3_bal_jaaz
from tools.generate_image_by_imagen_4_jaaz import generate_image_by_imagen_4_jaaz
from tools.generate_image_by_gpt_image_1_jaaz import generate_image_by_gpt_image_1_jaaz
from tools.generate_image_by_midjourney_jaaz import generate_image_by_midjourney_jaaz
from tools.intelligent_headline_tool import enhanced_intelligent_headline_tool

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/internal-tools", tags=["internal-tools"])

# Request/Response Models
class ImageGenerationRequest(BaseModel):
    prompt: str
    aspect_ratio: str = "16:9"
    model: Optional[str] = None

class ImageGenerationResponse(BaseModel):
    success: bool
    image_url: Optional[str] = None
    error: Optional[str] = None

class HeadlineGenerationRequest(BaseModel):
    campaign_objective: str = Field(
        default="drive_sales",
        description="Campaign objective: brand_awareness, lead_generation, customer_retention, engagement, drive_sales, or talent_acquisition"
    )
    unique_selling_proposition: str = Field(
        description="The main USP or value proposition for the headline"
    )
    brand_tone: str = Field(
        default="professional",
        description="Brand tone: expert_authoritative, professional, casual_friendly, trendy_hip, fun_playful, or urgent_action"
    )
    target_audience: str = Field(
        default="general",
        description="Target audience description"
    )
    competitive_context: Optional[str] = Field(
        default=None,
        description="Competitive positioning context"
    )
    synthesis_approach: str = Field(
        default="auto",
        description="Synthesis approach: 2_layer, 3_layer, or auto"
    )

class HeadlineGenerationResponse(BaseModel):
    success: bool
    headlines: List[Dict[str, Any]] = []
    method: str = ""
    quality_score: float = 0.0
    error: Optional[str] = None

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
        
        result = await generate_image_by_flux_1_1_pro(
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

@router.post("/generate-image/recraft-v3", response_model=ImageGenerationResponse)
async def generate_image_recraft_v3(request: ImageGenerationRequest):
    """Generate image using Recraft V3"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_recraft_v3_jaaz(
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
        logger.error(f"Error generating image with Recraft V3: {e}")
        return ImageGenerationResponse(
            success=False,
            error=str(e)
        )

@router.post("/generate-image/recraft-v3-replicate", response_model=ImageGenerationResponse)
async def generate_image_recraft_v3_replicate(request: ImageGenerationRequest):
    """Generate image using Recraft V3 via Replicate"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_recraft_v3_replicate(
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
        logger.error(f"Error generating image with Recraft V3 Replicate: {e}")
        return ImageGenerationResponse(
            success=False,
            error=str(e)
        )

@router.post("/generate-image/flux-kontext-pro", response_model=ImageGenerationResponse)
async def generate_image_flux_kontext_pro(request: ImageGenerationRequest):
    """Generate image using Flux Kontext Pro via Replicate"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_flux_kontext_pro_replicate(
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
        logger.error(f"Error generating image with Flux Kontext Pro: {e}")
        return ImageGenerationResponse(
            success=False,
            error=str(e)
        )

@router.post("/generate-image/flux-kontext-max", response_model=ImageGenerationResponse)
async def generate_image_flux_kontext_max(request: ImageGenerationRequest):
    """Generate image using Flux Kontext Max via Replicate"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_flux_kontext_max_replicate(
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
        logger.error(f"Error generating image with Flux Kontext Max: {e}")
        return ImageGenerationResponse(
            success=False,
            error=str(e)
        )

@router.post("/generate-image/imagen-4", response_model=ImageGenerationResponse)
async def generate_image_imagen_4(request: ImageGenerationRequest):
    """Generate image using Imagen 4 via Replicate"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_imagen_4_replicate(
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
        logger.error(f"Error generating image with Imagen 4: {e}")
        return ImageGenerationResponse(
            success=False,
            error=str(e)
        )

@router.post("/generate-image/doubao-seedream", response_model=ImageGenerationResponse)
async def generate_image_doubao_seedream(request: ImageGenerationRequest):
    """Generate image using Doubao Seedream via Volces"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_doubao_seedream_3_volces(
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
        logger.error(f"Error generating image with Doubao Seedream: {e}")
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
        
        result = await generate_image_by_ideogram3_bal_jaaz(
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
        
        result = await generate_image_by_imagen_4_jaaz(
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
        
        result = await generate_image_by_gpt_image_1_jaaz(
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

@router.post("/generate-image/midjourney", response_model=ImageGenerationResponse)
async def generate_image_midjourney(request: ImageGenerationRequest):
    """Generate image using Midjourney via Jaaz"""
    try:
        config = {
            'configurable': {
                'canvas_id': 'internal-tools',
                'session_id': 'internal-session'
            }
        }
        
        result = await generate_image_by_midjourney_jaaz(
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
        logger.error(f"Error generating image with Midjourney: {e}")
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
            # "recraft-v3",
            # "recraft-v3-replicate",
            # "flux-kontext-pro",
            # "flux-kontext-max",
            "imagen-4",
            # "doubao-seedream",
            # "ideogram3",
            "imagen-4-jaaz",
            "gpt-image-1",
            # "midjourney"
        ],
        "headline_generation": [
            "intelligent",
            # "scroll-stopping"
        ]
    }
