# services/websocket_service.py
from services.websocket_state import sio, get_all_socket_ids
from utils.logger_config import logger
import traceback
from typing import Any, Dict


async def broadcast_session_update(session_id: str, canvas_id: str | None, event: Dict[str, Any]):
    event_type = event.get('type', 'unknown')
    
    try:
        payload = {
            'canvas_id': canvas_id,
            'session_id': session_id,
            **event
        }
        
        # Get all connected socket IDs for logging
        socket_ids = get_all_socket_ids()
        
        # Always try to emit - skip_sid=None broadcasts to all connected clients
        # This works even if our tracking is out of sync
        await sio.emit('session_update', payload, skip_sid=None)
        
        if socket_ids:
            logger.debug(f"📤 Broadcast {event_type} event to {len(socket_ids)} tracked client(s) (session: {session_id[:8]}..., canvas: {canvas_id[:8] if canvas_id else 'None'}...)")
        else:
            # Don't warn - just emit anyway, Socket.IO will handle it
            logger.debug(f"📤 Broadcast {event_type} event (no tracked connections, but emitting anyway) (session: {session_id[:8]}..., canvas: {canvas_id[:8] if canvas_id else 'None'}...)")
        
    except Exception as e:
        logger.error(f"❌ Error broadcasting {event_type} for session {session_id}: {e}")
        logger.exception("Full exception details:")

# compatible with legacy codes
# TODO: All Broadcast should have a canvas_id


async def send_to_websocket(session_id: str, event: Dict[str, Any]):
    # Extract canvas_id from event if present, otherwise use None
    canvas_id = event.get('canvas_id', None)
    await broadcast_session_update(session_id, canvas_id, event)


async def broadcast_init_done():
    try:
        await sio.emit('init_done', {
            'type': 'init_done'
        })
        logger.info("Broadcasted init_done to all clients")
    except Exception as e:
        logger.error(f"Error broadcasting init_done: {e}")
        logger.exception("Full exception details:")
