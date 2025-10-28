import os
import sys
import io
from pathlib import Path
from dotenv import load_dotenv
from utils.logger_config import logger

logger.info("🚀 Starting Creative Forge server...")
logger.info(f"📍 Current working directory: {os.getcwd()}")
logger.info(f"📍 Script location: {__file__}")
logger.info(f"📍 Script parent: {Path(__file__).parent}")
logger.info(f"📍 Project root: {Path(__file__).parent.parent}")

# Log filesystem structure for debugging deployment
logger.info("\n📁 Filesystem structure analysis:")
current_path = Path(__file__).parent
logger.info(f"📂 Server directory ({current_path}):")
try:
    for item in current_path.iterdir():
        logger.info(f"   - {item.name} ({'dir' if item.is_dir() else 'file'})")
except Exception as e:
    logger.error(f"   ❌ Error reading server directory: {e}")

project_root = Path(__file__).parent.parent
logger.info(f"📂 Project root ({project_root}):")
try:
    for item in project_root.iterdir():
        logger.info(f"   - {item.name} ({'dir' if item.is_dir() else 'file'})")
except Exception as e:
    logger.error(f"   ❌ Error reading project root: {e}")

# Check if we're in a container
logger.info(f"\n🐳 Container detection:")
logger.info(f"   - Is /app directory: {Path('/app').exists()}")
logger.info(f"   - Is /app/.env file: {Path('/app/.env').exists()}")
logger.info(f"   - Current user: {os.getenv('USER', 'unknown')}")
logger.info(f"   - Home directory: {os.getenv('HOME', 'unknown')}")

# Log environment variables for AWS debugging
logger.info(f"\n🔐 Environment variables analysis:")
all_env = dict(os.environ)
logger.info(f"   - Total environment variables: {len(all_env)}")

# Check for AWS-specific environment variables
aws_vars = {k: v for k, v in all_env.items() if any(keyword in k.upper() for keyword in ['AWS', 'ECS', 'TASK', 'CONTAINER'])}
if aws_vars:
    logger.info(f"   - AWS/ECS variables found: {len(aws_vars)}")
    for k, v in aws_vars.items():
        # Don't log sensitive values, just show they exist
        logger.info(f"     • {k}: {'***' if 'SECRET' in k or 'KEY' in k or 'TOKEN' in k else v}")
else:
    logger.info(f"   - No AWS/ECS variables found")

# Check for our expected API keys
api_key_vars = ['OPENAI_API_KEY', 'GOOGLE_API_KEY', 'ANTHROPIC_API_KEY', 'LITELLM_API_KEY', 'FREEPIK_API_KEY']
logger.info(f"   - API Key availability:")
for var in api_key_vars:
    value = os.getenv(var)
    if value:
        logger.info(f"     ✅ {var}: {value[:10]}...")
    else:
        logger.warning(f"     ❌ {var}: Not found")

# Load environment variables from .env file - try multiple locations
logger.info(f"\n📄 .env file loading:")
env_paths = [
    Path(__file__).parent.parent / ".env",  # Project root (../env from server/main.py)
    Path(__file__).parent / ".env",  # Server directory
    Path("/app/.env"),  # Docker container
    Path(".env"),  # Current working directory
]

logger.info(f"   - Checking .env file locations:")
for i, env_path in enumerate(env_paths, 1):
    exists = env_path.exists()
    logger.info(f"     {i}. {env_path}: {'✅ EXISTS' if exists else '❌ Not found'}")
    if exists:
        try:
            size = env_path.stat().st_size
            logger.info(f"        📊 Size: {size} bytes")
        except Exception as e:
            logger.error(f"        ❌ Error reading file stats: {e}")

env_loaded = False
for env_path in env_paths:
    if env_path.exists():
        try:
            load_dotenv(env_path)
            logger.success(f"✅ Loaded environment variables from {env_path}")
            env_loaded = True
            break
        except Exception as e:
            logger.error(f"❌ Error loading {env_path}: {e}")
            continue

if not env_loaded:
    # If no .env file found, that's okay - use environment variables from container
    logger.info("ℹ️ No .env file found, using container environment variables")
    
    # In deployment, let's check if we have the expected variables anyway
    found_vars = []
    for var in api_key_vars:
        if os.getenv(var):
            found_vars.append(var)
    
    if found_vars:
        logger.success(f"✅ Found {len(found_vars)} API keys in environment: {found_vars}")
    else:
        logger.warning("⚠️ No API keys found in environment variables")

logger.info("🎯 Environment loading complete, starting application...\n")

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
    ssl_test,
    chat_router,
    settings,
    tool_confirmation,
    template_router,
    file_router,
    ad_generation_router,
    compliance_monitoring_router,
    image_manipulation_router,
    gallery_router,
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
app.include_router(ssl_test.router)
app.include_router(chat_router.router)
app.include_router(tool_confirmation.router)
app.include_router(template_router.router)
app.include_router(file_router.router)
app.include_router(ad_generation_router.router)
app.include_router(compliance_monitoring_router.router)
app.include_router(custom_gpt_router)
app.include_router(internal_tools_router.router)
app.include_router(image_manipulation_router.router)
app.include_router(gallery_router.router)


# Add serve_file endpoint at root /api level for frontend compatibility
@app.get("/api/serve_file")
async def serve_file_compatibility(file_path: str, request: Request):
    """Compatibility endpoint for /api/serve_file requests"""
    from services.file_service import file_service
    
    logger.info(f"🌐 /api/serve_file endpoint called")
    logger.info(f"   📥 file_path parameter: {file_path}")
    logger.info(f"   🌍 Client IP: {request.client.host if request.client else 'unknown'}")
    logger.info(f"   🔗 User-Agent: {request.headers.get('user-agent', 'unknown')}")
    
    try:
        result = file_service.handle_serve_file_request(file_path)
        logger.info(f"✅ Successfully handled serve_file request for: {file_path}")
        return result
    except Exception as e:
        logger.error(f"❌ Error in serve_file_compatibility: {str(e)}")
        logger.exception("Full exception details:")
        raise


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
