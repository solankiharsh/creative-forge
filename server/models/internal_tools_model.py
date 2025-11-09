"""
Internal Tools Models
Request/Response models for internal tool endpoints
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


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

