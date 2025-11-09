from fastapi import APIRouter, HTTPException
from typing import Dict, Any
from services.websocket_service import send_to_websocket
from services.tool_confirmation_manager import tool_confirmation_manager
from models.tool_confirmation_model import ToolConfirmationRequest

router = APIRouter(prefix="/api")


@router.post("/tool_confirmation")
async def handle_tool_confirmation(request: ToolConfirmationRequest):
    """Handle tool call confirmation"""
    try:
        if request.confirmed:
            # Confirm tool call
            success = tool_confirmation_manager.confirm_tool(request.tool_call_id)
            if success:
                await send_to_websocket(
                    request.session_id,
                    {'type': 'tool_call_confirmed', 'id': request.tool_call_id},
                )
            else:
                raise HTTPException(
                    status_code=404, detail="Tool call not found or already processed"
                )
        else:
            # Cancel tool call
            success = tool_confirmation_manager.cancel_confirmation(
                request.tool_call_id
            )
            if success:
                await send_to_websocket(
                    request.session_id,
                    {'type': 'tool_call_cancelled', 'id': request.tool_call_id},
                )
            else:
                raise HTTPException(
                    status_code=404, detail="Tool call not found or already processed"
                )

        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
