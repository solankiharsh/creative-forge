import os
import sys
import io
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file - try multiple locations
env_paths = [
    Path(__file__).parent.parent / ".env",  # Project root (../env from server/main.py)
    Path(__file__).parent / ".env",  # Server directory
    Path("/app/.env"),  # Docker container
    Path(".env"),  # Current working directory
]

for env_path in env_paths:
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✅ Loaded environment variables from {env_path}")
        break
else:
    # If no .env file found, that's okay - use environment variables from container
    print("ℹ️ No .env file found, using container environment variables")
    pass

# Ensure stdout and stderr use utf-8 encoding to prevent emoji logs from crashing python server
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")
print('Importing websocket_router')
from routers.websocket_router import *  # DO NOT DELETE THIS LINE, OTHERWISE, WEBSOCKET WILL NOT WORK

print('Importing routers')
from routers import (
    internal_tools_router,
    config_router,
    image_router,
    root_router,
    workspace,
    canvas,
    ssl_test,
    chat_router,
    settings,
    tool_confirmation,
    template_router,
    file_router,
    ad_generation_router,
    compliance_monitoring_router,
)
from routers.custom_gpt_router import router as custom_gpt_router
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import argparse
from contextlib import asynccontextmanager
from starlette.types import Scope
from starlette.responses import Response
import socketio.asgi  # type: ignore
from starlette.requests import Request

print('Importing websocket_state')
from services.websocket_state import sio

print('Importing websocket_service')
from services.websocket_service import broadcast_init_done

print('Importing config_service')
from services.config_service import config_service

print('Importing tool_service')
from services.tool_service import tool_service

print('Importing ad generation services')
from services.claude_service import claude_service
from services.compliance_service import compliance_service
from services.document_service import document_service
from services.ad_generation_config import ad_generation_config

print('Importing logging service')
from services.supabase_logging_service import supabase_logging_service


async def initialize():
    print('Initializing config_service')
    await config_service.initialize()
    
    print('Initializing Supabase logging service')
    await supabase_logging_service.initialize()
    print('Initializing broadcast_init_done')
    await broadcast_init_done()
    print('Initializing claude_service')
    await claude_service.initialize()
    print("Initializing ad_generation_config")
    # ad_generation_config is initialized automatically when imported

root_dir = os.path.dirname(__file__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # onstartup
    # TODO: Check if will be racing conditions when user send chat request but tools and models are not initialized yet.
    await initialize()
    await tool_service.initialize()
    yield
    # onshutdown


print('Creating FastAPI app')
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
print('Including routers')
app.include_router(config_router.router)
app.include_router(settings.router)
app.include_router(root_router.router)
app.include_router(canvas.router)
app.include_router(workspace.router)
app.include_router(image_router.router)
app.include_router(ssl_test.router)
app.include_router(chat_router.router)
app.include_router(tool_confirmation.router)
app.include_router(template_router.router)
app.include_router(file_router.router)
app.include_router(ad_generation_router.router)
app.include_router(compliance_monitoring_router.router)
app.include_router(custom_gpt_router)
app.include_router(internal_tools_router.router)


# Add serve_file endpoint at root /api level for frontend compatibility
@app.get("/api/serve_file")
async def serve_file_compatibility(file_path: str, request: Request):
    """Compatibility endpoint for /api/serve_file requests"""
    from services.file_service import file_service

    return file_service.handle_serve_file_request(file_path)


# Add this after your existing routes, around line 100
@app.get("/health")
async def health_check():
    """Health check endpoint for ECS"""
    return {"status": "healthy", "timestamp": "2025-09-11T17:30:00Z"}


# Mount the React build directory
react_build_dir = os.environ.get(
    'UI_DIST_DIR', os.path.join(os.path.dirname(root_dir), "react", "dist")
)

# Check if React build exists
react_build_exists = os.path.exists(react_build_dir)
react_index_exists = os.path.exists(os.path.join(react_build_dir, "index.html"))

print(f"React build directory: {react_build_dir}")
print(f"React build exists: {react_build_exists}")
print(f"React index.html exists: {react_index_exists}")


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
    print("Mounted React assets")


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


print('Creating socketio app')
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

    print("🌟Starting server, UI_DIST_DIR:", os.environ.get('UI_DIST_DIR'))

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
