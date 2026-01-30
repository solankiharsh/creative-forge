"""
Authentication Router for Creative Forge

Handles SSO authentication from Aditude (ad-generator) and other auth-related endpoints.
"""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional
import httpx
import os
from loguru import logger

router = APIRouter(prefix="/api/auth", tags=["auth"])


class SSOValidateRequest(BaseModel):
    """Request body for SSO token validation"""
    token: str
    email: str


class SSOValidateResponse(BaseModel):
    """Response for SSO token validation"""
    valid: bool
    email: Optional[str] = None
    name: Optional[str] = None
    error: Optional[str] = None


@router.post("/sso/validate", response_model=SSOValidateResponse)
async def validate_sso_token(request: SSOValidateRequest):
    """
    Validate an SSO token from Aditude (Okta access token).
    
    This endpoint validates the Okta access token by calling Okta's userinfo endpoint.
    If valid, it returns the user's email and name for Supabase authentication.
    
    Security:
    - Token is validated against Okta's userinfo endpoint
    - Only accepts tokens from the configured Okta issuer
    """
    try:
        # Get Okta issuer from environment (should match Aditude's config)
        okta_issuer = os.getenv("OKTA_ISSUER") or os.getenv("AUTH_OKTA_ISSUER")
        
        if not okta_issuer:
            logger.warning("OKTA_ISSUER not configured, SSO validation disabled")
            return SSOValidateResponse(
                valid=False,
                error="SSO not configured on server"
            )
        
        # Validate token by calling Okta's userinfo endpoint
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{okta_issuer}/v1/userinfo",
                headers={"Authorization": f"Bearer {request.token}"},
                timeout=10.0
            )
            
            if response.status_code != 200:
                logger.warning(f"SSO token validation failed: {response.status_code}")
                return SSOValidateResponse(
                    valid=False,
                    error="Invalid or expired token"
                )
            
            user_info = response.json()
            
            # Verify email matches
            if user_info.get("email") != request.email:
                logger.warning(f"SSO email mismatch: {user_info.get('email')} != {request.email}")
                return SSOValidateResponse(
                    valid=False,
                    error="Email mismatch"
                )
            
            logger.info(f"SSO token validated for user: {request.email}")
            return SSOValidateResponse(
                valid=True,
                email=user_info.get("email"),
                name=user_info.get("name") or user_info.get("preferred_username")
            )
            
    except httpx.TimeoutException:
        logger.error("SSO validation timeout")
        return SSOValidateResponse(
            valid=False,
            error="Validation timeout"
        )
    except Exception as e:
        logger.error(f"SSO validation error: {e}")
        return SSOValidateResponse(
            valid=False,
            error="Validation failed"
        )


@router.get("/health")
async def auth_health():
    """Health check for auth router"""
    okta_configured = bool(os.getenv("OKTA_ISSUER") or os.getenv("AUTH_OKTA_ISSUER"))
    return {
        "status": "ok",
        "okta_configured": okta_configured
    }

