"""
API authentication and rate limiting for public endpoints.
Share CREATIVE_FORGE_API_KEY with trusted coworkers to access image/video generation APIs.
"""

import os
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
    """
    required_key = get_required_api_key()
    if not required_key:
        return  # No key configured - endpoints are open (legacy)
    if not x_api_key or x_api_key != required_key:
        raise HTTPException(
            status_code=403,
            detail="Invalid or missing API key. Include X-API-Key header.",
        )


# Simple in-memory rate limiter (per IP)
_rate_limit_lock = Lock()
_rate_limit_store: dict[str, list[float]] = defaultdict(list)
RATE_LIMIT_WINDOW = 60  # seconds
IMAGE_RATE_LIMIT = 30   # requests per window
VIDEO_RATE_LIMIT = 5    # requests per window (expensive)


def _get_client_ip(request: Request) -> str:
    """Get client IP for rate limiting."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def check_rate_limit(request: Request, limit: int) -> None:
    """Raise 429 if client exceeds rate limit."""
    now = time.time()
    ip = _get_client_ip(request)

    with _rate_limit_lock:
        timestamps = _rate_limit_store[ip]
        # Remove old entries
        timestamps[:] = [t for t in timestamps if now - t < RATE_LIMIT_WINDOW]
        if len(timestamps) >= limit:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Max {limit} requests per minute.",
            )
        timestamps.append(now)
