"""
Compliance data models for Cobocop integration.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class ComplianceStatus(str, Enum):
    """Compliance status enumeration."""
    COMPLIANT = "COMPLIANT"
    NON_COMPLIANT = "NON-COMPLIANT"
    PENDING = "PENDING"
    ERROR = "ERROR"


class ComplianceSeverity(str, Enum):
    """Compliance severity enumeration."""
    NONE = "N/A"  # For COMPLIANT images (API returns None object)
    MINOR = "MINOR"
    MAJOR = "MAJOR"
    CRITICAL = "CRITICAL"


class ComplianceCategory(str, Enum):
    """Compliance category enumeration."""
    # Original categories
    NO_INAPPROPRIATE_CONTENT = "No Inappropriate Content"
    COMPLIANCE_RISK = "Compliance & Risk"
    BRAND_SAFETY = "Brand Safety"
    REGULATORY = "Regulatory"
    UNKNOWN = "Unknown"
    
    # Cobocop API categories discovered through testing
    NO_FALSE_PROMISES = "No False Promises"
    INCLUDE_RISK_DISCLAIMERS = "Include Risk Disclaimers"
    BE_CLEAR_ABOUT_PARTNERSHIPS = "Be Clear About Partnerships"
    DO_NOT_IMPERSONATE_DERIV = "Do Not Impersonate Deriv"
    COMMUNICATION_AND_TRANSPARENCY = "CommunicationAndTransparency - No False Promises"

    # API returns this with a typo, so we need to handle it
    NO_INAPPROPRIATE_CONTENT_TYPO = "No Inapproriate Content"


class ComplianceResult(BaseModel):
    """Individual compliance check result."""
    status: ComplianceStatus = Field(..., description="Compliance status")
    category: ComplianceCategory = Field(..., description="Compliance category")
    evidence: str = Field(..., description="Detailed evidence of compliance decision")
    severity: ComplianceSeverity = Field(default=ComplianceSeverity.NONE, description="Severity level")
    recommendation: Optional[str] = Field(None, description="Recommendation for non-compliant content")
    guidelines: str = Field(..., description="Guidelines used for checking")
    checked_at: Optional[str] = Field(None, description="Timestamp when checked")
    raw_response: Optional[Dict[str, Any]] = Field(None, description="Raw API response")


class ImageComplianceInfo(BaseModel):
    """Compliance information for an image."""
    image_id: str = Field(..., description="Unique image identifier")
    image_path: Optional[str] = Field(None, description="Path to image file")
    image_base64: Optional[str] = Field(None, description="Base64 encoded image data")
    compliance_result: Optional[ComplianceResult] = Field(None, description="Compliance check result")
    is_checked: bool = Field(default=False, description="Whether compliance has been checked")
    created_at: Optional[str] = Field(None, description="When the image was created")
    updated_at: Optional[str] = Field(None, description="When compliance was last updated")


class ComplianceSummary(BaseModel):
    """Summary of compliance results for multiple images."""
    total_images: int = Field(..., description="Total number of images checked")
    compliant_count: int = Field(..., description="Number of compliant images")
    non_compliant_count: int = Field(..., description="Number of non-compliant images")
    error_count: int = Field(..., description="Number of images with errors")
    pending_count: int = Field(..., description="Number of images pending check")
    compliance_rate: float = Field(..., description="Overall compliance rate (0.0 to 1.0)")
    images: List[ImageComplianceInfo] = Field(..., description="List of image compliance info")


class ComplianceCheckRequest(BaseModel):
    """Request model for compliance checking."""
    image_id: str = Field(..., description="Image identifier")
    image_path: Optional[str] = Field(None, description="Path to image file")
    image_base64: Optional[str] = Field(None, description="Base64 encoded image data")
    guidelines: str = Field(default="affiliates", description="Guidelines to use for checking")
    force_recheck: bool = Field(default=False, description="Force recheck even if already checked")


class ComplianceCheckResponse(BaseModel):
    """Response model for compliance checking."""
    success: bool = Field(..., description="Whether the check was successful")
    image_id: str = Field(..., description="Image identifier")
    compliance_result: Optional[ComplianceResult] = Field(None, description="Compliance result if successful")
    error: Optional[str] = Field(None, description="Error message if failed")


class ComplianceOverviewResponse(BaseModel):
    """Response model for compliance overview."""
    success: bool = Field(..., description="Whether the request was successful")
    summary: Optional[ComplianceSummary] = Field(None, description="Compliance summary if successful")
    error: Optional[str] = Field(None, description="Error message if failed")
