from fastapi import APIRouter, Request
from services.config_service import config_service
from services.env_config_service import env_config_service

# from tools.video_models_dynamic import register_video_models  # Disabled video models
from services.tool_service import tool_service

router = APIRouter(prefix="/api/config")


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
    try:
        env_values = env_config_service.get_all_env_values()
        provider_configs = env_config_service.get_provider_configs()
        
        return {
            "success": True,
            "env_values": env_values,
            "provider_configs": provider_configs,
            "message": f"Found environment values for {len(env_values)} configuration keys"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "env_values": {},
            "provider_configs": {}
        }
