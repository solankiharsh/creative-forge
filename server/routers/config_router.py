from fastapi import APIRouter, Request
from services.config_service import config_service
from services.env_config_service import env_config_service
import logging

# from tools.video_models_dynamic import register_video_models  # Disabled video models
from services.tool_service import tool_service

router = APIRouter(prefix="/api/config")

# Get logger for this module
logger = logging.getLogger(__name__)


@router.get("/exists")
async def config_exists():
    return {"exists": config_service.exists_config()}


@router.get("")
async def get_config():
    return config_service.app_config


@router.post("")
async def update_config(request: Request):
    data = await request.json()
    res = await config_service.update_config(data)

    await tool_service.initialize()
    return res


@router.get("/env-defaults")
async def get_env_defaults():
    """
    Get configuration defaults from environment variables
    This endpoint provides auto-fill values for the UI settings
    """
    logger.info("🌐 /api/config/env-defaults endpoint called")
    
    try:
        logger.info("📊 Getting environment values...")
        env_values = env_config_service.get_all_env_values()
        logger.info(f"   ✅ Found {len(env_values)} environment values")
        
        logger.info("🔧 Getting provider configurations...")
        provider_configs = env_config_service.get_provider_configs()
        logger.info(f"   ✅ Found configurations for {len(provider_configs)} providers")
        
        # Log what we found for debugging
        if provider_configs:
            logger.info("📋 Provider configurations found:")
            for provider, config in provider_configs.items():
                logger.info(f"   • {provider}: {list(config.keys())}")
        else:
            logger.info("⚠️ No provider configurations found")
        
        if env_values:
            logger.info(f"🔑 Environment values found: {list(env_values.keys())}")
        else:
            logger.info("⚠️ No environment values found")

        response = {
            "success": True,
            "env_values": env_values,
            "provider_configs": provider_configs,
            "message": f"Found environment values for {len(env_values)} configuration keys"
        }
        
        logger.info(f"✅ Returning response with {len(provider_configs)} providers and {len(env_values)} env values")
        return response
        
    except Exception as e:
        logger.error(f"❌ Error in get_env_defaults: {str(e)}")
        logger.exception("Full exception details:")
        return {
            "success": False,
            "error": str(e),
            "env_values": {},
            "provider_configs": {}
        }
