"""
API authentication and rate limiting for public endpoints.
Share CREATIVE_FORGE_API_KEY with trusted coworkers to access image/video generation APIs.
"""

import os
import secrets
import time
from collections import defaultdict
from threading import Lock

from fastapi import Header, HTTPException, Request


# API key validation
def get_required_api_key() -> str | None:
    """Get API key from env. If set, endpoints require it."""
    return os.getenv("CREATIVE_FORGE_API_KEY", "").strip() or None


async def verify_api_key(
    x_api_key: str | None = Header(None, alias="X-API-Key"),
) -> None:
    """
    Verify X-API-Key header. Required when CREATIVE_FORGE_API_KEY is set in env.
    Uses constant-time comparison to prevent timing attacks.
    """
    required_key = get_required_api_key()
    if not required_key:
        return  # No key configured - endpoints are open (legacy)
    if not x_api_key or not secrets.compare_digest(x_api_key, required_key):
        raise HTTPException(
            status_code=403,
            detail="Invalid or missing API key. Include X-API-Key header.",
        )


# Simple in-memory rate limiter (per IP)
# Note: In-memory limits are lost on restart; use Redis for distributed deployments.
_rate_limit_lock = Lock()
_rate_limit_store: dict[str, list[float]] = defaultdict(list)
RATE_LIMIT_WINDOW = 60  # seconds
BURST_WINDOW = 10  # seconds - prevents all requests being sent instantly
IMAGE_RATE_LIMIT = int(os.getenv("IMAGE_RATE_LIMIT", "30"))
VIDEO_RATE_LIMIT = int(os.getenv("VIDEO_RATE_LIMIT", "5"))
IMAGE_BURST_LIMIT = 10  # max requests in BURST_WINDOW
VIDEO_BURST_LIMIT = 2


def _get_client_ip(request: Request) -> str:
    """Get client IP for rate limiting."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def check_rate_limit(request: Request, limit: int, burst_limit: int | None = None) -> None:
    """Raise 429 if client exceeds rate limit or burst limit."""
    now = time.time()
    ip = _get_client_ip(request)

    with _rate_limit_lock:
        timestamps = _rate_limit_store[ip]
        # Remove old entries outside main window
        timestamps[:] = [t for t in timestamps if now - t < RATE_LIMIT_WINDOW]
        if len(timestamps) >= limit:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Max {limit} requests per minute.",
            )
        # Burst protection: limit requests in short window
        if burst_limit is not None:
            recent = [t for t in timestamps if now - t < BURST_WINDOW]
            if len(recent) >= burst_limit:
                raise HTTPException(
                    status_code=429,
                    detail="Burst limit exceeded. Please slow down.",
                )
        timestamps.append(now)
