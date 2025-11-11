"""
Image Manipulation Models
Request/Response models for image manipulation operations
"""

from typing import Optional
from pydantic import BaseModel, Field


class RemoveBackgroundRequest(BaseModel):
    image_url: str = Field(..., description="URL or base64 data of the image to process")


class RemoveBackgroundResponse(BaseModel):
    success: bool
    result_url: Optional[str] = None
    error: Optional[str] = None


class UpscaleRequest(BaseModel):
    image_data: str = Field(..., description="Base64 encoded image data")
    scale_factor: str = Field(default="2x", description="Scale factor (2x, 4x, etc.)")
    optimized_for: str = Field(default="standard", description="Optimization type")
    creativity: int = Field(default=2, ge=0, le=10, description="Creativity level")


class UpscaleResponse(BaseModel):
    success: bool
    result_url: Optional[str] = None
    error: Optional[str] = None


class ExpandRequest(BaseModel):
    image_data: str = Field(..., description="Base64 encoded image data")
    left: int = Field(default=1024, ge=0, description="Pixels to expand on left side")
    right: int = Field(default=1024, ge=0, description="Pixels to expand on right side")
    top: int = Field(default=1024, ge=0, description="Pixels to expand on top")
    bottom: int = Field(default=1024, ge=0, description="Pixels to expand on bottom")
    prompt: str = Field(default="", description="Optional prompt for expansion style")


class ExpandResponse(BaseModel):
    success: bool
    result_url: Optional[str] = None
    error: Optional[str] = None

