import os
from fastapi.responses import FileResponse
from fastapi.concurrency import run_in_threadpool
from common import DEFAULT_PORT
from tools.utils.image_canvas_utils import generate_file_id
from services.config_service import FILES_DIR

from PIL import Image
from io import BytesIO
from fastapi import APIRouter, HTTPException, UploadFile, File
import httpx
import aiofiles
from mimetypes import guess_type
from utils.http_client import HttpClient
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

# Import compliance models and services
from models.compliance_model import (
    ComplianceCheckRequest, 
    ComplianceCheckResponse, 
    ComplianceOverviewResponse,
    ComplianceSummary,
    ImageComplianceInfo,
    ComplianceResult,
    ComplianceStatus,
    ComplianceCategory,
    ComplianceSeverity
)
from services.cobocop_client import CobocopClient
from utils.logger_config import logger
from services.storage_service import storage_service

router = APIRouter(prefix="/api")
os.makedirs(FILES_DIR, exist_ok=True)


@router.post("/upload_image")
async def upload_image(file: UploadFile = File(...), max_size_mb: float = 3.0):
    logger.debug(f'🦄upload_image file: {file.filename}')

    file_id = generate_file_id()
    filename = file.filename or ''

    # Read the file content
    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading file: {e}")
    original_size_mb = len(content) / (1024 * 1024)  # Convert to MB

    # Open the image from bytes to get its dimensions
    with Image.open(BytesIO(content)) as img:
        width, height = img.size

        # Check if compression is needed
        if original_size_mb > max_size_mb:
            logger.info(
                f'🦄 Image size ({original_size_mb:.2f}MB) exceeds limit ({max_size_mb}MB), compressing...'
            )

            # Convert to RGB if necessary (for JPEG compression)
            if img.mode in ('RGBA', 'LA', 'P'):
                # Create a white background for transparent images
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(
                    img, mask=img.split()[-1] if img.mode == 'RGBA' else None
                )
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')

            # Compress the image
            compressed_content = compress_image(img, max_size_mb)

            # Save compressed image using Image.save
            extension = 'jpg'  # Force JPEG for compressed images
            file_path = os.path.join(FILES_DIR, f'{file_id}.{extension}')

            # Create new image from compressed content and save
            with Image.open(BytesIO(compressed_content)) as compressed_img:
                width, height = compressed_img.size
                await run_in_threadpool(
                    compressed_img.save,
                    file_path,
                    format='JPEG',
                    quality=95,
                    optimize=True,
                )
                # compressed_img.save(file_path, format='JPEG', quality=95, optimize=True)

            final_size_mb = len(compressed_content) / (1024 * 1024)
            logger.info(
                f'🦄 Compressed from {original_size_mb:.2f}MB to {final_size_mb:.2f}MB'
            )
        else:
            # Determine the file extension from original file
            mime_type, _ = guess_type(filename)
            if mime_type and mime_type.startswith('image/'):
                extension = mime_type.split('/')[-1]
                # Handle common image format mappings
                if extension == 'jpeg':
                    extension = 'jpg'
            else:
                extension = 'jpg'  # Default to jpg for unknown types

            # Save original image using Image.save
            file_path = os.path.join(FILES_DIR, f'{file_id}.{extension}')

            # Determine save format based on extension
            save_format = (
                'JPEG' if extension.lower() in ['jpg', 'jpeg'] else extension.upper()
            )
            if save_format == 'JPEG':
                img = img.convert('RGB')

            # img.save(file_path, format=save_format)
            await run_in_threadpool(img.save, file_path, format=save_format)

    # End of upload_image - Now upload to Supabase Storage
    logger.debug(f'🦄upload_image file_path: {file_path}')
    
    # Determine content type
    mime_type = f'image/{extension}' if extension != 'jpg' else 'image/jpeg'
    
    # Determine environment
    import os
    is_local_dev = os.getenv('ENVIRONMENT', 'dev') in ['dev', 'development', 'local']
    
    # 🎯 PRIMARY: Always try Supabase Storage first
    storage_url = None
    supabase_available = False
    
    try:
        # Read file content for Supabase upload
        with open(file_path, 'rb') as f:
            file_data = f.read()
        
        # Upload to Supabase Storage with directory structure
        storage_filename = f"{file_id}.{extension}"
        storage_url = await storage_service.upload_file(
            storage_filename,
            file_data,
            content_type=mime_type,
            directory="canvases"  # Organized in canvases/ directory
        )
        supabase_available = True
        logger.info(f"✅ PRIMARY: Uploaded to Supabase Storage: {storage_url}")
    except Exception as e:
        logger.warning(f"⚠️ Supabase Storage unavailable: {e}")
        if not is_local_dev:
            # In production, Supabase failure is critical
            logger.error(f"❌ PRODUCTION: Supabase Storage required but failed!")
        # Fallback to local storage (only works in development)
    
    # Build response - prioritize Supabase URL
    if supabase_available and storage_url:
        # ✅ Supabase Storage (PRIMARY) - globally accessible
        primary_url = storage_url
        logger.debug(f"📦 Using Supabase Storage URL (globally accessible)")
    else:
        # ⚠️ Local Storage (FALLBACK) - only works in development
        primary_url = f'http://localhost:{DEFAULT_PORT}/api/file/{file_id}.{extension}'
        if not is_local_dev:
            logger.error(f"❌ Local storage in PRODUCTION - files will be lost on restart!")
        else:
            logger.debug(f"📁 Using local storage (development mode)")
    
    return {
        'file_id': f'{file_id}.{extension}',
        'url': primary_url,  # PRIMARY: Supabase if available, local as fallback
        'storage_url': storage_url,  # Supabase URL (if available)
        'local_url': f'http://localhost:{DEFAULT_PORT}/api/file/{file_id}.{extension}',
        'storage_type': 'supabase' if supabase_available else 'local',  # For debugging
        'width': width,
        'height': height,
    }


def compress_image(img: Image.Image, max_size_mb: float) -> bytes:
    """
    Compress an image to be under the specified size limit.
    """
    # Start with high quality
    quality = 95

    while quality > 10:
        # Save to bytes buffer
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=quality, optimize=True)

        # Check size
        size_mb = len(buffer.getvalue()) / (1024 * 1024)

        if size_mb <= max_size_mb:
            return buffer.getvalue()

        # Reduce quality for next iteration
        quality -= 10

    # If still too large, try reducing dimensions
    original_width, original_height = img.size
    scale_factor = 0.8

    while scale_factor > 0.3:
        new_width = int(original_width * scale_factor)
        new_height = int(original_height * scale_factor)
        resized_img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

        # Try with moderate quality
        buffer = BytesIO()
        resized_img.save(buffer, format='JPEG', quality=70, optimize=True)

        size_mb = len(buffer.getvalue()) / (1024 * 1024)

        if size_mb <= max_size_mb:
            return buffer.getvalue()

        scale_factor -= 0.1

    # Last resort: very low quality
    buffer = BytesIO()
    resized_img.save(buffer, format='JPEG', quality=30, optimize=True)
    return buffer.getvalue()


# File download interface
@router.get("/file/{file_id}")
async def get_file(file_id: str):
    """
    Serve a file with environment-based logic.
    Uses enhanced file service only in LOCAL environment.
    """
    import os
    
    # Check environment
    environment = os.getenv('ENVIRONMENT', 'dev')
    is_local = environment in ['local', 'development']
    
    if is_local:
        # LOCAL: Use original behavior (local files only)
        file_path = os.path.join(FILES_DIR, f'{file_id}')
        logger.debug(f'🦄get_file file_id: {file_id} (LOCAL - Local Only)')
        
        if os.path.exists(file_path):
            logger.debug(f"📁 Serving from local disk: {file_path}")
            return FileResponse(file_path)
        else:
            logger.warning(f"⚠️ File not found: {file_id}")
            raise HTTPException(status_code=404, detail="File not found")
    else:
        # DEV/PROD: Use enhanced file service with Supabase Storage support
        from services.enhanced_file_service import enhanced_file_service
        logger.debug(f'🦄get_file file_id: {file_id} (DEV/PROD - Enhanced)')
        
        try:
            return enhanced_file_service.serve_file(file_id)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"❌ Error serving file {file_id}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/comfyui/object_info")
async def get_object_info(data: dict):
    url = data.get('url', '')
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")

    try:
        timeout = httpx.Timeout(10.0)
        async with HttpClient.create(timeout=timeout) as client:
            response = await client.get(f"{url}/api/object_info")
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"ComfyUI server returned status {response.status_code}",
                )
    except Exception as e:
        if "ConnectError" in str(type(e)) or "timeout" in str(e).lower():
            logger.error(f"ComfyUI connection error: {str(e)}")
            raise HTTPException(
                status_code=503,
                detail="ComfyUI server is not available. Please make sure ComfyUI is running.",
            )
        logger.error(f"Unexpected error connecting to ComfyUI: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"Failed to connect to ComfyUI: {str(e)}"
        )


# Compliance endpoints
@router.post("/compliance/check", response_model=ComplianceCheckResponse)
async def check_image_compliance(request: ComplianceCheckRequest):
    """
    Check compliance for a single image.
    """
    try:
        cobocop_client = CobocopClient()
        
        if request.image_path:
            # Check using file path
            compliance_response = cobocop_client.check_image_compliance(
                request.image_path, 
                request.guidelines
            )
        elif request.image_base64:
            # Check using base64 data
            compliance_response = cobocop_client.check_image_base64_compliance(
                request.image_base64, 
                request.guidelines
            )
        else:
            raise HTTPException(
                status_code=400, 
                detail="Either image_path or image_base64 must be provided"
            )
        
        # Convert response to our compliance model with proper error handling
        try:
            # Handle prefixed categories with either ": " or " - " separators
            category_str = compliance_response["category"]
            
            # Strip any prefix before the actual category name
            if " - " in category_str or ": " in category_str:
                # Normalize both separators to " - " then split
                parts = category_str.replace(": ", " - ").split(" - ", 1)
                if len(parts) == 2:
                    category_str = parts[1].strip()
            
            category = ComplianceCategory(category_str)
        except ValueError as e:
            raise ValueError(f"Unknown compliance category '{compliance_response['category']}' returned by Cobocop API. Supported categories: {[c.value for c in ComplianceCategory]}")
        
        try:
            severity_value = compliance_response.get("severity")
            if severity_value is None:
                severity = ComplianceSeverity.NONE
            else:
                severity = ComplianceSeverity(severity_value)
        except ValueError as e:
            raise ValueError(f"Unknown compliance severity '{severity_value}' returned by Cobocop API. Supported severities: {[s.value for s in ComplianceSeverity]}")
        
        try:
            status = ComplianceStatus(compliance_response["status"])
        except ValueError as e:
            raise ValueError(f"Unknown compliance status '{compliance_response['status']}' returned by Cobocop API. Supported statuses: {[s.value for s in ComplianceStatus]}")
        
        compliance_result = ComplianceResult(
            status=status,
            category=category,
            evidence=compliance_response["evidence"],
            severity=severity,
            recommendation=compliance_response.get("recommendation"),
            guidelines=request.guidelines,
            checked_at=datetime.now().isoformat(),
            raw_response=compliance_response.get("raw_response")
        )
        
        return ComplianceCheckResponse(
            success=True,
            image_id=request.image_id,
            compliance_result=compliance_result
        )
        
    except Exception as e:
        return ComplianceCheckResponse(
            success=False,
            image_id=request.image_id,
            error=str(e)
        )


@router.post("/compliance/check-multiple")
async def check_multiple_images_compliance(
    image_requests: List[ComplianceCheckRequest]
):
    """
    Check compliance for multiple images.
    """
    try:
        cobocop_client = CobocopClient()
        results = []
        
        for request in image_requests:
            try:
                if request.image_path:
                    compliance_response = cobocop_client.check_image_compliance(
                        request.image_path, 
                        request.guidelines
                    )
                elif request.image_base64:
                    compliance_response = cobocop_client.check_image_base64_compliance(
                        request.image_base64, 
                        request.guidelines
                    )
                else:
                    results.append(ComplianceCheckResponse(
                        success=False,
                        image_id=request.image_id,
                        error="Either image_path or image_base64 must be provided"
                    ))
                    continue
                
                # Convert response to our compliance model with proper error handling
                try:
                    # Handle prefixed categories with either ": " or " - " separators
                    category_str = compliance_response["category"]
                    
                    # Strip any prefix before the actual category name
                    if " - " in category_str or ": " in category_str:
                        # Normalize both separators to " - " then split
                        parts = category_str.replace(": ", " - ").split(" - ", 1)
                        if len(parts) == 2:
                            category_str = parts[1].strip()
                    
                    category = ComplianceCategory(category_str)
                except ValueError as e:
                    raise ValueError(f"Unknown compliance category '{compliance_response['category']}' returned by Cobocop API. Supported categories: {[c.value for c in ComplianceCategory]}")
                
                try:
                    severity_value = compliance_response.get("severity")
                    if severity_value is None:
                        severity = ComplianceSeverity.NONE
                    else:
                        severity = ComplianceSeverity(severity_value)
                except ValueError as e:
                    raise ValueError(f"Unknown compliance severity '{severity_value}' returned by Cobocop API. Supported severities: {[s.value for s in ComplianceSeverity]}")
                
                try:
                    status = ComplianceStatus(compliance_response["status"])
                except ValueError as e:
                    raise ValueError(f"Unknown compliance status '{compliance_response['status']}' returned by Cobocop API. Supported statuses: {[s.value for s in ComplianceStatus]}")
                
                compliance_result = ComplianceResult(
                    status=status,
                    category=category,
                    evidence=compliance_response["evidence"],
                    severity=severity,
                    recommendation=compliance_response.get("recommendation"),
                    guidelines=request.guidelines,
                    checked_at=datetime.now().isoformat(),
                    raw_response=compliance_response.get("raw_response")
                )
                
                results.append(ComplianceCheckResponse(
                    success=True,
                    image_id=request.image_id,
                    compliance_result=compliance_result
                ))
                
            except Exception as e:
                results.append(ComplianceCheckResponse(
                    success=False,
                    image_id=request.image_id,
                    error=str(e)
                ))
        
        return {"results": results}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to check compliance: {str(e)}")


@router.get("/compliance/overview", response_model=ComplianceOverviewResponse)
async def get_compliance_overview():
    """
    Get compliance overview for all checked images.
    This is a placeholder - in a real implementation, you'd store compliance results
    in a database and retrieve them here.
    """
    try:
        # This is a placeholder implementation
        # In a real app, you'd query a database for stored compliance results
        summary = ComplianceSummary(
            total_images=0,
            compliant_count=0,
            non_compliant_count=0,
            error_count=0,
            pending_count=0,
            compliance_rate=0.0,
            images=[]
        )
        
        return ComplianceOverviewResponse(
            success=True,
            summary=summary
        )
        
    except Exception as e:
        return ComplianceOverviewResponse(
            success=False,
            error=str(e)
        )
