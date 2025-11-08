import os
import sys
import io
from pathlib import Path
from dotenv import load_dotenv
from utils.logger_config import logger

# Load .env file before anything else to ensure environment variables are available
env_paths = [
    Path(__file__).parent.parent / ".env",  # Project root
    Path(__file__).parent / ".env",  # Server directory
    Path(".env"),  # Current working directory
]

loaded_env_file = None
for env_path in env_paths:
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=True)
        loaded_env_file = env_path
        logger.info(f"✅ Loaded environment variables from {env_path}")
        break

if not loaded_env_file:
    logger.debug("⚠️ No .env file found, using system environment variables only")

logger.info("🚀 Starting Creative Forge server...")
logger.info(f"📍 Current working directory: {os.getcwd()}")
logger.info(f"📍 Script location: {__file__}")
logger.info(f"📍 Script parent: {Path(__file__).parent}")
logger.info(f"📍 Project root: {Path(__file__).parent.parent}")


# Ensure stdout and stderr use utf-8 encoding to prevent emoji logs from crashing python server
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")
logger.debug('Importing websocket_router')
from routers.websocket_router import *  # DO NOT DELETE THIS LINE, OTHERWISE, WEBSOCKET WILL NOT WORK

logger.debug('Importing routers')
from routers import (
    internal_tools_router,
    config_router,
    image_router,
    root_router,
    workspace,
    canvas,
    chat_router,
    settings,
    tool_confirmation,
    template_router,
    file_router,
    image_manipulation_router,
    gallery_router,
)
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import argparse
from contextlib import asynccontextmanager
from starlette.types import Scope
from starlette.responses import Response
import socketio.asgi  # type: ignore
from starlette.requests import Request

logger.debug('Importing websocket_state')
from services.websocket_state import sio

logger.debug('Importing websocket_service')
from services.websocket_service import broadcast_init_done

logger.debug('Importing config_service')
from services.config_service import config_service

logger.debug('Importing tool_service')
from services.tool_service import tool_service

logger.debug('Importing ad generation services')
from services.claude_service import claude_service
from services.compliance_service import compliance_service
from services.document_service import document_service
from services.ad_generation_config import ad_generation_config

logger.debug('Importing logging service')
from services.supabase_logging_service import supabase_logging_service


async def initialize():
    logger.info('Initializing config_service')
    await config_service.initialize()
    
    logger.info('Initializing Supabase logging service')
    await supabase_logging_service.initialize()
    logger.info('Initializing broadcast_init_done')
    await broadcast_init_done()
    logger.info('Initializing claude_service')
    await claude_service.initialize()
    logger.info("Initializing ad_generation_config")
    # ad_generation_config is initialized automatically when imported

root_dir = os.path.dirname(__file__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # onstartup
    # TODO: Check if will be racing conditions when user send chat request but tools and models are not initialized yet.
    await initialize()
    await tool_service.initialize()
    
    # Start background task for database cleanup
    import asyncio
    from services.db_service import db_service
    
    async def cleanup_task():
        """Periodic database connection cleanup"""
        while True:
            try:
                await asyncio.sleep(60)  # Cleanup every 60 seconds (psycopg3 is more efficient)
                if hasattr(db_service, 'cleanup_connections'):
                    await db_service.cleanup_connections()
            except Exception as e:
                logger.error(f"Database cleanup error: {e}")
    
    # Start the cleanup task
    cleanup_task_handle = asyncio.create_task(cleanup_task())
    
    yield
    
    # onshutdown
    cleanup_task_handle.cancel()
    try:
        await cleanup_task_handle
    except asyncio.CancelledError:
        pass


logger.info('Creating FastAPI app')
app = FastAPI(lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5174",
        "http://127.0.0.1:5175",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
logger.info('Including routers')
app.include_router(config_router.router)
app.include_router(settings.router)
app.include_router(root_router.router)
app.include_router(canvas.router)
app.include_router(workspace.router)
app.include_router(image_router.router)
app.include_router(chat_router.router)
app.include_router(tool_confirmation.router)
app.include_router(template_router.router)
app.include_router(file_router.router)
app.include_router(internal_tools_router.router)
app.include_router(image_manipulation_router.router)
app.include_router(gallery_router.router)


# Add serve_file endpoint at root /api level for frontend compatibility
@app.get("/api/serve_file")
async def serve_file_compatibility(file_path: str, request: Request):
    """Compatibility endpoint for /api/serve_file requests with graceful Range handling"""
    from services.file_service import file_service
    from fastapi.responses import StreamingResponse
    from fastapi import HTTPException
    import re
    
    logger.debug(f"🌐 /api/serve_file: {file_path}")
    
    try:
        result = await file_service.handle_serve_file_request(file_path)
        
        # If result is a RedirectResponse (Supabase), return it as-is
        if isinstance(result, RedirectResponse):
            return result
        
        # If result is a FileResponse, handle Range requests gracefully
        if isinstance(result, FileResponse):
            range_header = request.headers.get("range")
            
            if range_header:
                # Parse Range header (e.g., "bytes=0-1023")
                match = re.match(r"bytes=(\d+)-(\d*)", range_header)
                if match:
                    start = int(match.group(1))
                    end = int(match.group(2)) if match.group(2) else None
                    
                    # Get file path from FileResponse
                    # FileResponse.path is a Path object or string
                    file_path_obj = Path(result.path) if hasattr(result, 'path') else None
                    
                    if file_path_obj and file_path_obj.exists():
                        file_size = file_path_obj.stat().st_size
                        
                        # Validate range
                        if start >= file_size or (end is not None and end >= file_size) or (end is not None and start > end):
                            # Invalid range - serve full file instead of 416
                            logger.debug(f"⚠️ Invalid Range header ({range_header}), serving full file")
                            result.headers.pop("Content-Range", None)
                            result.headers["Content-Length"] = str(file_size)
                            return result
                        
                        # Valid range - FileResponse will handle it automatically
                        # Just ensure Content-Length is set correctly
                        if end is None:
                            end = file_size - 1
                        content_length = end - start + 1
                        result.headers["Content-Length"] = str(content_length)
                        result.headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"
                        result.status_code = 206  # Partial Content
                    else:
                        # File path not accessible or doesn't exist - serve full file
                        logger.debug(f"⚠️ File path not accessible, serving full file")
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error in serve_file_compatibility: {str(e)}")
        logger.exception("Full exception details:")
        raise HTTPException(status_code=500, detail="Internal server error")


# Add this after your existing routes, around line 100
@app.get("/health")
async def health_check():
    """Health check endpoint for ECS"""
    from services.db_service import db_service
    
    # Check database health
    db_health = await db_service.health_check()
    
    return {
        "status": "healthy" if db_health["status"] == "healthy" else "unhealthy",
        "database": db_health,
        "timestamp": "2025-09-11T17:30:00Z"
    }


# Mount the React build directory
react_build_dir = os.environ.get(
    'UI_DIST_DIR', os.path.join(os.path.dirname(root_dir), "react", "dist")
)

# Check if React build exists
react_build_exists = os.path.exists(react_build_dir)
react_index_exists = os.path.exists(os.path.join(react_build_dir, "index.html"))

logger.info(f"React build directory: {react_build_dir}")
logger.info(f"React build exists: {react_build_exists}")
logger.info(f"React index.html exists: {react_index_exists}")


# No cache static file class
class NoCacheStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code == 200:
            response.headers["Cache-Control"] = (
                "no-store, no-cache, must-revalidate, max-age=0"
            )
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response


# Only mount static files if they exist
static_site = os.path.join(react_build_dir, "assets")
if os.path.exists(static_site):
    app.mount("/assets", NoCacheStaticFiles(directory=static_site), name="assets")
    logger.info("Mounted React assets")


@app.get("/")
async def serve_react_app():
    """Serve React app or fallback message"""
    if react_index_exists:
        response = FileResponse(os.path.join(react_build_dir, "index.html"))
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
    else:
        return JSONResponse(
            content={
                "message": "Creative Forge API Server",
                "status": "running"
            },
            status_code=200
        )


logger.info('Creating socketio app')
socket_app = socketio.asgi.ASGIApp(sio, other_asgi_app=app, socketio_path='/socket.io')  # type: ignore

if __name__ == "__main__":
    # bypass localhost request for proxy, fix ollama proxy issue
    _bypass = {"127.0.0.1", "localhost", "::1"}
    current = set(os.environ.get("no_proxy", "").split(",")) | set(
        os.environ.get("NO_PROXY", "").split(",")
    )
    os.environ["no_proxy"] = os.environ["NO_PROXY"] = ",".join(
        sorted(_bypass | current - {""})
    )

    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--port',
        type=int,
        default=8080,
        help='Port to run the server on',  # Changed default port
    )
    args = parser.parse_args()
    import uvicorn

    logger.info("🌟Starting server, UI_DIST_DIR:", os.environ.get('UI_DIST_DIR'))

    host = os.environ.get('HOST', '0.0.0.0')  # Changed default host
    # Run in production mode with proper configuration
    uvicorn.run(
        socket_app,
        host=host,
        port=args.port,
        log_level="info",
        access_log=True,
        loop="asyncio",
    )

# Add catch-all route for SPA routing (must be last)
@app.get("/{full_path:path}")
async def serve_spa_routes(full_path: str):
    """Catch-all route for SPA routing - serves React app for any path not handled by API routes"""
    # Skip API routes and static files
    if full_path.startswith('api/') or full_path.startswith('ws/') or full_path.startswith('file/'):
        return JSONResponse(
            content={"detail": "Not Found"},
            status_code=404
        )
    
    # For all other paths, serve the React app
    if react_index_exists:
        response = FileResponse(os.path.join(react_build_dir, "index.html"))
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
    else:
        return JSONResponse(
            content={
                "message": "Creative Forge API Server",
                "status": "running",
                "path": full_path
            },
            status_code=200
        )
