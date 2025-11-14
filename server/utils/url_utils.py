"""
URL utility functions for validating and converting URLs
Handles CDN URL detection, Supabase URL validation, and URL conversion
"""

from urllib.parse import urlparse
from typing import Optional
from utils.logger_config import logger


def is_cdn_url(url: str) -> bool:
    """
    Check if a URL is a CDN URL (Freepik, Replicate, etc.)
    
    Args:
        url: URL to check
        
    Returns:
        True if URL is a CDN URL, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    # Normalize URL for checking
    url_lower = url.lower()
    
    # Check for known CDN patterns
    cdn_patterns = [
        'cdn-magnific.freepik.com',
        'freepik.com',
        'replicate.delivery',
        'pbxt.replicate.delivery',
    ]
    
    for pattern in cdn_patterns:
        if pattern in url_lower:
            # Make sure it's not a Supabase URL that happens to contain the pattern
            if 'supabase' not in url_lower and 'storage' not in url_lower:
                return True
    
    return False


def is_localhost_url(url: str) -> bool:
    """
    Check if a URL is a localhost URL
    
    Args:
        url: URL to check
        
    Returns:
        True if URL is localhost, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    return url.startswith('http://localhost') or url.startswith('http://127.0.0.1')


def is_supabase_url(url: str) -> bool:
    """
    Check if a URL is a Supabase Storage URL
    
    Args:
        url: URL to check
        
    Returns:
        True if URL is a Supabase URL, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    try:
        parsed = urlparse(url)
        # Check if domain contains supabase.co
        return 'supabase.co' in parsed.netloc.lower() and 'storage' in parsed.path.lower()
    except Exception:
        # If parsing fails, fall back to string matching
        url_lower = url.lower()
        return 'supabase.co' in url_lower and 'storage' in url_lower


def validate_and_force_supabase_url(
    url: str,
    filename: str,
    storage_service,
    fallback_to_relative: bool = True
) -> str:
    """
    Validate URL and force Supabase URL if needed
    
    Args:
        url: Current URL (may be CDN, localhost, or Supabase)
        filename: Filename to construct Supabase URL if needed
        storage_service: Storage service instance with storage_url and bucket_name
        fallback_to_relative: If True, fall back to relative URL if Supabase URL can't be constructed
        
    Returns:
        Validated Supabase URL (or relative URL as fallback)
    """
    if not url:
        if fallback_to_relative:
            return f"/api/file/{filename}"
        raise ValueError("URL is empty and no fallback allowed")
    
    # If already a Supabase URL, return as-is
    if is_supabase_url(url):
        return url
    
    # Reject CDN URLs
    if is_cdn_url(url):
        logger.warning(f"⚠️ Rejecting CDN URL, forcing Supabase URL: {url[:100]}...")
        supabase_url = f"{storage_service.storage_url}/object/public/{storage_service.bucket_name}/canvases/{filename}"
        logger.info(f"✅ Forced Supabase URL: {supabase_url[:100]}...")
        return supabase_url
    
    # Reject localhost URLs
    if is_localhost_url(url):
        logger.warning(f"⚠️ Rejecting localhost URL, forcing Supabase URL: {url[:100]}...")
        supabase_url = f"{storage_service.storage_url}/object/public/{storage_service.bucket_name}/canvases/{filename}"
        logger.info(f"✅ Forced Supabase URL: {supabase_url[:100]}...")
        return supabase_url
    
    # Unknown URL format - construct Supabase URL
    logger.info(f"⚠️ Unknown URL format, constructing Supabase URL: {url[:100]}...")
    supabase_url = f"{storage_service.storage_url}/object/public/{storage_service.bucket_name}/canvases/{filename}"
    return supabase_url


def extract_filename_from_cdn_url(cdn_url: str) -> Optional[str]:
    """
    Extract filename from various CDN URL formats
    
    Supports:
    - Freepik: https://cdn-magnific.freepik.com/seedream-v4-{uuid}-0.jpeg?token=...
    - Replicate: https://replicate.delivery/pbxt/.../{filename}
    - Generic: Extract from path or query parameters
    
    Args:
        cdn_url: CDN URL to extract filename from
        
    Returns:
        Filename if extracted, None otherwise
    """
    if not cdn_url or not isinstance(cdn_url, str):
        return None
    
    try:
        parsed = urlparse(cdn_url)
        path = parsed.path
        
        # Try Freepik pattern: seedream-v4-{uuid}-0.{ext}
        import re
        freepik_match = re.search(r'seedream-v4-([^/]+\.(jpeg|jpg|png|webp|gif|webm|mp4))', path)
        if freepik_match:
            return freepik_match.group(1)
        
        # Try Replicate pattern: /pbxt/.../{filename}
        replicate_match = re.search(r'/([^/]+\.(jpeg|jpg|png|webp|gif|webm|mp4))(?:\?|$)', path)
        if replicate_match:
            return replicate_match.group(1)
        
        # Generic: Extract last part of path
        if path:
            filename = path.split('/')[-1]
            # Remove query parameters if present
            filename = filename.split('?')[0]
            if filename and '.' in filename:
                return filename
        
        return None
    except Exception as e:
        logger.warning(f"⚠️ Failed to extract filename from CDN URL: {e}")
        return None

