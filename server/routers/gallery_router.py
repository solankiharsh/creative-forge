"""
Gallery Router for Creative Forge
Handles image gallery and library functionality
"""

import os
from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from services.storage_service import storage_service
from utils.logger_config import logger

router = APIRouter(prefix="/api")

@router.get("/gallery/images")
async def get_gallery_images(limit: int = 20, offset: int = 0):
    """
    Get images from Supabase Storage gallery with pagination
    
    Args:
        limit: Maximum number of images to return (default: 20)
        offset: Pagination offset (default: 0)
        
    Returns:
        Dictionary with images, total_count, has_more, and pagination info
    """
    try:
        # List files from Supabase Storage canvases directory
        # Request limit+1 to check if there are more pages
        files = await storage_service.list_files(
            prefix="canvases/", 
            limit=limit + 1, 
            offset=offset
        )
        
        # Check if there are more pages
        has_more = len(files) > limit
        if has_more:
            files = files[:limit]  # Remove the extra item
        
        # Filter for image files and format response
        images = []
        for file in files:
            if file.get('name', '').lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
                # Get public URL for the image
                public_url = storage_service.get_public_url(f"canvases/{file['name']}")
                
                # Get model information from database
                model_info = None
                try:
                    from services.db_service import db_service
                    # Try to find the image in template_assets table
                    assets = await db_service.get_template_assets_by_filename(file['name'])
                    if assets:
                        model_info = {
                            "model": assets[0].get('model'),
                            "provider": assets[0].get('provider'),
                            "original_prompt": assets[0].get('original_prompt')
                        }
                except Exception as e:
                    logger.debug(f"Could not get model info for {file['name']}: {e}")
                
                # Get file size from metadata if available
                file_size = 0
                if 'metadata' in file and file['metadata']:
                    file_size = file['metadata'].get('size', 0)
                elif 'size' in file:
                    file_size = file.get('size', 0)
                
                image_data = {
                    "name": file['name'],
                    "path": f"canvases/{file['name']}",  # Storage path
                    "url": public_url,  # Public URL
                    "type": "image",
                    "size": file_size,
                    "mtime": file.get('created_at', 0),
                    "is_directory": False,
                    "is_media": True,
                    "has_thumbnail": True,
                    "model_info": model_info  # Add model information
                }
                images.append(image_data)
        
        # Get total count for pagination info (simplified - use has_more for now)
        # Total count can be expensive, so we'll calculate it only when needed
        total_count = None  # Will be calculated separately if needed
        
        logger.info(f"✅ Gallery: Found {len(images)} images (offset={offset}, limit={limit}, has_more={has_more})")
        
        return {
            "images": images,
            "pagination": {
                "offset": offset,
                "limit": limit,
                "total_count": total_count,
                "has_more": has_more,
                "next_offset": offset + limit if has_more else None
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting gallery images: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get gallery images: {str(e)}")

@router.get("/gallery/images/count")
async def get_gallery_images_count():
    """
    Get total count of images in gallery
    
    Returns:
        Total count of images
    """
    try:
        # Get all files to count images
        files = await storage_service.list_files(prefix="canvases/", limit=1000, offset=0)
        
        # Count image files
        image_count = sum(1 for file in files 
                         if file.get('name', '').lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')))
        
        return {"count": image_count}
        
    except Exception as e:
        logger.error(f"❌ Error counting gallery images: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to count gallery images: {str(e)}")

@router.get("/gallery/images/{filename}")
async def get_gallery_image(filename: str):
    """
    Get specific image from gallery
    
    Args:
        filename: Name of the image file
        
    Returns:
        Image file response
    """
    try:
        # Check if file exists in Supabase Storage
        file_exists = await storage_service.file_exists(f"canvases/{filename}")
        
        if not file_exists:
            raise HTTPException(status_code=404, detail="Image not found")
        
        # Get public URL and redirect to it
        public_url = storage_service.get_public_url(f"canvases/{filename}")
        
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url=public_url, status_code=307)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error getting gallery image {filename}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get gallery image: {str(e)}")
