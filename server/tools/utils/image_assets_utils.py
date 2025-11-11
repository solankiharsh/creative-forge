"""
Image Assets Utilities for Creative Forge
Handles saving PIL overlay images to the assets library
"""

import os
import time
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from PIL import Image
import base64
from loguru import logger

# Get the user data directory
USER_DATA_DIR = Path(__file__).parent.parent.parent / "user_data" / "files"
USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

def save_pil_overlay_to_assets(
    pil_image: Image.Image,
    headline: str = "",
    subheadline: str = "",
    session_id: str = "",
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Save a PIL overlay image to the assets library
    
    Args:
        pil_image: PIL Image object with overlays
        headline: Headline text for filename
        subheadline: Subheadline text for filename
        session_id: Session ID for organization
        metadata: Additional metadata to save
        
    Returns:
        Dict with file info and URL
    """
    try:
        # Generate unique filename
        timestamp = int(time.time())
        safe_headline = "".join(c for c in headline if c.isalnum() or c in (' ', '_')).strip()[:30]
        safe_subheadline = "".join(c for c in subheadline if c.isalnum() or c in (' ', '_')).strip()[:20]
        
        if safe_headline:
            filename = f"branded_ad_{safe_headline}_{timestamp}.png"
        elif safe_subheadline:
            filename = f"branded_ad_{safe_subheadline}_{timestamp}.png"
        else:
            filename = f"branded_ad_{timestamp}.png"
        
        # Ensure filename is unique
        file_path = USER_DATA_DIR / filename
        counter = 1
        while file_path.exists():
            name, ext = os.path.splitext(filename)
            filename = f"{name}_{counter}{ext}"
            file_path = USER_DATA_DIR / filename
            counter += 1
        
        # Save the PIL image with metadata
        pnginfo = None
        if metadata:
            from PIL.PngImagePlugin import PngInfo
            pnginfo = PngInfo()
            for key, value in metadata.items():
                try:
                    pnginfo.add_text(str(key), str(value))
                except Exception as e:
                    logger.warning(f"Failed to add metadata {key}: {e}")
        
        # Save as PNG with high quality
        pil_image.save(file_path, format='PNG', optimize=True, pnginfo=pnginfo)
        
        # Get image dimensions
        width, height = pil_image.size
        
        # Create file info
        file_info = {
            'filename': filename,
            'file_path': str(file_path),
            'url': f'/api/file/{filename}',
            'width': width,
            'height': height,
            'size_bytes': file_path.stat().st_size,
            'created_at': timestamp,
            'session_id': session_id,
            'headline': headline,
            'subheadline': subheadline,
            'type': 'branded_ad'
        }
        
        logger.info(f"✅ Saved PIL overlay image to assets: {filename}")
        logger.info(f"   📏 Dimensions: {width}x{height}")
        logger.info(f"   📦 Size: {file_info['size_bytes']} bytes")
        logger.info(f"   🎯 Session: {session_id}")
        
        return file_info
        
    except Exception as e:
        logger.error(f"❌ Error saving PIL overlay to assets: {e}")
        raise

def save_base64_image_to_assets(
    base64_image: str,
    headline: str = "",
    subheadline: str = "",
    session_id: str = "",
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Save a base64 encoded image to the assets library
    
    Args:
        base64_image: Base64 encoded image string
        headline: Headline text for filename
        subheadline: Subheadline text for filename
        session_id: Session ID for organization
        metadata: Additional metadata to save
        
    Returns:
        Dict with file info and URL
    """
    try:
        # Decode base64 image
        if base64_image.startswith('data:image'):
            # Remove data URL prefix
            base64_data = base64_image.split(',')[1]
        else:
            base64_data = base64_image
        
        image_data = base64.b64decode(base64_data)
        
        # Create PIL image
        pil_image = Image.open(io.BytesIO(image_data))
        
        # Save using the PIL function
        return save_pil_overlay_to_assets(
            pil_image=pil_image,
            headline=headline,
            subheadline=subheadline,
            session_id=session_id,
            metadata=metadata
        )
        
    except Exception as e:
        logger.error(f"❌ Error saving base64 image to assets: {e}")
        raise

def get_assets_library_images(session_id: Optional[str] = None) -> list[Dict[str, Any]]:
    """
    Get all images from the assets library
    
    Args:
        session_id: Optional session ID to filter by
        
    Returns:
        List of image info dictionaries
    """
    try:
        images = []
        
        for file_path in USER_DATA_DIR.glob("*.png"):
            if file_path.is_file():
                # Get file stats
                stat = file_path.stat()
                
                # Try to get image dimensions
                try:
                    with Image.open(file_path) as img:
                        width, height = img.size
                except:
                    width, height = 0, 0
                
                # Create image info
                image_info = {
                    'filename': file_path.name,
                    'file_path': str(file_path),
                    'url': f'/api/file/{file_path.name}',
                    'width': width,
                    'height': height,
                    'size_bytes': stat.st_size,
                    'created_at': int(stat.st_mtime),
                    'modified_at': int(stat.st_mtime)
                }
                
                # Add session filter if specified
                if session_id is None or image_info.get('session_id') == session_id:
                    images.append(image_info)
        
        # Sort by creation time (newest first)
        images.sort(key=lambda x: x['created_at'], reverse=True)
        
        logger.info(f"📚 Found {len(images)} images in assets library")
        return images
        
    except Exception as e:
        logger.error(f"❌ Error getting assets library images: {e}")
        return []
