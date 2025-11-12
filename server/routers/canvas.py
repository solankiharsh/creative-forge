from fastapi import APIRouter, Request, HTTPException
from typing import Dict, List, Any

# from routers.agent import chat
from services.chat_service import handle_chat
from services.db_service import db_service
from utils.logger_config import logger
import asyncio
import json

router = APIRouter(prefix="/api/canvas")


@router.get("/list")
async def list_canvases():
    """List all canvases with error handling"""
    try:
        return await db_service.list_canvases()
    except Exception as e:
        logger.error(f"❌ Error listing canvases: {e}")
        logger.exception("Full traceback:")
        raise HTTPException(status_code=500, detail=f"Failed to list canvases: {str(e)}")


@router.post("/create")
async def create_canvas(request: Request):
    data = await request.json()
    id = data.get('canvas_id')
    name = data.get('name')
    template_metadata = data.get('template_metadata')  # NEW: Extract template metadata

    # ✅ FIX: Create canvas FIRST before starting chat processing
    # This ensures canvas_id exists in DB when chat session tries to reference it
    await db_service.create_canvas(id, name, template_metadata)  # Pass template_metadata
    
    # Now start chat processing (async task)
    asyncio.create_task(handle_chat(data))
    return {"id": id}


@router.get("/{id}")
async def get_canvas(id: str):
    return await db_service.get_canvas_data(id)


@router.post("/{id}/save")
async def save_canvas(id: str, request: Request):
    payload = await request.json()
    data_str = json.dumps(payload['data'])
    await db_service.save_canvas_data(id, data_str, payload['thumbnail'])
    return {"id": id}


@router.post("/{id}/rename")
async def rename_canvas(id: str, request: Request):
    try:
        data = await request.json()
        name = data.get('name')
        
        if not name:
            raise HTTPException(status_code=400, detail="Name is required")
        
        await db_service.rename_canvas(id, name)
        logger.info(f"Canvas {id} renamed to: {name}")
        return {"id": id, "name": name}
    except Exception as e:
        logger.error(f"Failed to rename canvas {id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to rename canvas: {str(e)}")


@router.delete("/{id}/delete")
async def delete_canvas(id: str):
    await db_service.delete_canvas(id)
    return {"id": id}


@router.post("/{id}/share")
async def share_canvas(id: str, request: Request):
    """Share a canvas"""
    data = await request.json()
    is_public = data.get('is_public', True)
    cover_image = data.get('cover_image')

    await db_service.share_canvas(id, is_public, cover_image)

    # Get the updated canvas to return share_id
    canvas = await db_service.get_canvas_data(id)
    logger.debug(f"Canvas data returned: {canvas}")
    logger.debug(
        f"share_id from canvas: {canvas.get('share_id') if canvas else 'None'}"
    )

    result = {
        "id": id,
        "is_public": is_public,
        "share_id": canvas.get('share_id') if canvas else None,
    }
    logger.debug(f"Final share endpoint result: {result}")
    return result


@router.get("/shared/{share_id}")
async def get_shared_canvas(share_id: str) -> Dict[str, Any]:
    """Get a shared canvas by share_id"""
    canvas = await db_service.get_shared_canvas(share_id)  # type: ignore
    if not canvas:
        raise HTTPException(status_code=404, detail="Shared canvas not found")
    return canvas  # type: ignore


@router.get("/public/list")
async def list_public_canvases() -> List[Dict[str, Any]]:
    """List all public canvases"""
    return await db_service.list_public_canvases()


@router.post("/{id}/fix")
async def fix_canvas_elements(id: str):
    """Fix canvas elements with error status that have valid fileIds"""
    try:
        from services.canvas_placeholder_service import fix_elements_with_error_status
        fixed_count = await fix_elements_with_error_status(id)
        logger.info(f"Fixed {fixed_count} element(s) in canvas {id}")
        return {"id": id, "fixed_count": fixed_count, "message": f"Fixed {fixed_count} element(s)"}
    except Exception as e:
        logger.error(f"Failed to fix canvas {id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fix canvas: {str(e)}")
