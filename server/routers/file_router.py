"""
File Router for Creative Forge
Handles file serving for user-generated images, videos, and other files.
"""

from fastapi import APIRouter, Request
from services.file_service import file_service

# Main file router for /api/file endpoints
router = APIRouter(prefix="/api/file", tags=["files"])


@router.get("/{filename:path}")
async def serve_file(filename: str, request: Request):
    """
    Serve user-generated files (images, videos, etc.)

    Args:
        filename: The name of the file to serve
        request: FastAPI request object for logging

    Returns:
        FileResponse with the requested file
    """
    return await file_service.serve_file(filename)


# Additional endpoint for backward compatibility with existing canvas data
@router.get("/legacy/{filename:path}")
async def serve_file_legacy(filename: str, request: Request):
    """
    Legacy endpoint for backward compatibility
    Maps to the same functionality as the main endpoint
    """
    return await file_service.serve_file(filename)


# Handle the /api/serve_file requests that the frontend is making
@router.get("/serve_file")
async def serve_file_query(file_path: str, request: Request):
    """
    Handle /api/serve_file?file_path=... requests
    Maps placeholder names to actual files
    """
    return await file_service.handle_serve_file_request(file_path)
