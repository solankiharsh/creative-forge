"""
Settings Router - Settings router module

This module provides API endpoints related to settings, including:
- Check if settings file exists
- Get and update settings
- Proxy configuration management
- Proxy connection test

Main endpoints:
- GET /api/settings/exists - Check if settings file exists
- GET /api/settings - Get all settings (sensitive information has been masked)
- POST /api/settings - Update settings
- GET /api/settings/proxy/status - Get proxy status
- GET /api/settings/proxy/test - Test proxy connection
- GET /api/settings/proxy - Get proxy settings
- POST /api/settings/proxy - Update proxy settings
- GET /api/settings/knowledge/enabled - Get list of enabled knowledge bases
Dependencies:
- services.settings_service - Settings service
- services.db_service - Database service
- services.config_service - Configuration service
- services.knowledge_service - Knowledge base service
"""

import json
import os
import shutil
import httpx
from fastapi import APIRouter, HTTPException, Request, UploadFile, File, Form
from services.db_service import db_service
from services.settings_service import settings_service
from services.tool_service import tool_service
from services.knowledge_service import list_user_enabled_knowledge
from pydantic import BaseModel

# Create settings related router, all endpoints start with /api/settings
router = APIRouter(prefix="/api/settings")


@router.get("/exists")
async def settings_exists():
    """
    Check if the settings file exists

    Returns:
        dict: A dictionary containing the exists field, indicating whether the settings file exists

    Description:
        Used to check if the initial settings guide needs to be displayed.
        If the settings file does not exist, it usually needs to guide the user to perform initial configuration.
    """
    return {"exists": await settings_service.exists_settings()}


@router.get("")
async def get_settings():
    """
    Get all settings configurations

    Returns:
        dict: A complete settings configuration dictionary, sensitive information has been masked

    Description:
        Returns all application settings, including proxy configurations, system prompts, etc.
        Sensitive information (such as passwords) is replaced with '*' characters to protect privacy.
        Settings will be merged with default configurations to ensure all required keys exist.
    """
    return settings_service.get_settings()


@router.post("")
async def update_settings(request: Request):
    """
    Update settings configurations

    Args:
        request (Request): HTTP request object, containing the settings data to be updated

    Returns:
        dict: Operation result, containing status and message fields

    Description:
        Receives JSON formatted settings data and updates it to the configuration file.
        Supports partial updates, new data will be merged with existing settings instead of replacing them.

    Example:
        POST /api/settings
        {
            "proxy": "http://proxy.com:8080"  // or "no_proxy" or "system"
        }
    """
    data = await request.json()
    result = await settings_service.update_settings(data)
    return result


@router.get("/proxy/status")
async def get_proxy_status():
    """
    Get proxy configuration status

    Returns:
        dict: Proxy status information, containing the following fields:
            - enable (bool): Whether the proxy is enabled
            - configured (bool): Whether the proxy is correctly configured
            - message (str): Status description information

    Description:
        Checks the current proxy configuration status, including whether it is enabled and correctly configured.
        This endpoint does not expose the complete proxy URL to protect security.

    Status Logic:
        - enable=True, configured=True: Proxy is enabled and correctly configured
        - enable=True, configured=False: Proxy is enabled but configured incorrectly
        - enable=False, configured=False: Proxy is not enabled
    """
    # Get proxy configuration from settings
    settings = settings_service.get_raw_settings()
    proxy_setting = settings.get('proxy', 'system')

    if proxy_setting == 'no_proxy':
        # Do not use proxy
        return {"enable": False, "configured": True, "message": "Proxy is disabled"}
    elif proxy_setting == 'system':
        # Use system proxy
        return {"enable": True, "configured": True, "message": "Using system proxy"}
    elif proxy_setting.startswith(('http://', 'https://', 'socks4://', 'socks5://')):
        # Use specified proxy URL
        return {"enable": True, "configured": True, "message": "Using custom proxy"}
    else:
        # Proxy configuration format is incorrect
        return {
            "enable": True,
            "configured": False,
            "message": "Proxy configuration is invalid",
        }


@router.get("/proxy")
async def get_proxy_settings():
    """
    Get proxy settings

    Returns:
        dict: Proxy configuration dictionary, containing the proxy field

    Description:
        Only returns proxy related settings, does not include other configuration items.
        Used to load data for the proxy settings page.

    Response Format:
        {
            "proxy": "no_proxy" | "system" | "http://proxy.example.com:8080"
        }
    """
    proxy_config = settings_service.get_proxy_config()
    return {"proxy": proxy_config}


@router.post("/proxy")
async def update_proxy_settings(request: Request):
    """
    Update proxy settings

    Args:
        request (Request): HTTP request object, containing proxy configuration data

    Returns:
        dict: Operation result, containing status and message fields

    Raises:
        HTTPException: Raised when the proxy configuration data format is incorrect

    Description:
        Only updates proxy related settings, does not affect other configuration items.
        Proxy configuration should be an object containing the "proxy" key.

    Example:
        POST /api/settings/proxy
        {
            "proxy": "no_proxy"  // Do not use proxy
        }
        或
        {
            "proxy": "system"  // Use system proxy
        }
        或
        {
            "proxy": "http://proxy.example.com:8080"  // Use specified proxy
        }
    """
    proxy_data = await request.json()

    # Validate proxy data format
    if not isinstance(proxy_data, dict) or "proxy" not in proxy_data:
        raise HTTPException(
            status_code=400,
            detail="Invalid proxy configuration. Expected format: {'proxy': 'value'}",
        )

    proxy_value = proxy_data["proxy"]

    # Validate proxy value format
    if not isinstance(proxy_value, str):
        raise HTTPException(status_code=400, detail="Proxy value must be a string")

    # Validate proxy value validity
    if proxy_value not in ['no_proxy', 'system'] and not proxy_value.startswith(
        ('http://', 'https://', 'socks4://', 'socks5://')
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid proxy value. Must be 'no_proxy', 'system', or a valid proxy URL",
        )

    # Update proxy settings
    result = await settings_service.update_settings({"proxy": proxy_value})
    return result


class CreateWorkflowRequest(BaseModel):
    name: str
    api_json: dict  # or str if you want it as string
    description: str
    inputs: list  # or str if you want it as string
    outputs: str = None


@router.post("/comfyui/create_workflow")
async def create_workflow(request: CreateWorkflowRequest):
    if not request.name:
        raise HTTPException(status_code=400, detail="Name is required")
    if not request.api_json:
        raise HTTPException(status_code=400, detail="API JSON is required")
    if not request.description:
        raise HTTPException(status_code=400, detail="Description is required")
    if not request.inputs:
        raise HTTPException(status_code=400, detail="Inputs are required")
    try:
        name = request.name.replace(" ", "_")
        api_json = json.dumps(request.api_json)
        inputs = json.dumps(request.inputs)
        outputs = json.dumps(request.outputs)
        await db_service.create_comfy_workflow(
            name, api_json, request.description, inputs, outputs
        )
        await tool_service.initialize()
        return {"success": True}
    except Exception as e:
        raise HTTPException(
            status_code=400, detail=f"Failed to create workflow: {str(e)}"
        )


@router.get("/comfyui/list_workflows")
async def list_workflows():
    return await db_service.list_comfy_workflows()


@router.delete("/comfyui/delete_workflow/{id}")
async def delete_workflow(id: int):
    result = await db_service.delete_comfy_workflow(id)
    await tool_service.initialize()
    return result


@router.post("/comfyui/proxy")
async def comfyui_proxy(request: Request):
    try:
        # Get target URL and path from request
        data = await request.json()
        target_url = data.get(
            "url"
        )  # Frontend passed ComfyUI address (e.g. http://127.0.0.1:8188)
        path = data.get("path", "")  # Request path (e.g. /system_stats)

        if not target_url or not path:
            raise HTTPException(
                status_code=400, detail="Missing 'url' or 'path' in request body"
            )

        # Construct full ComfyUI request URL
        full_url = f"{target_url}{path}"

        # Use httpx to forward request (supports GET/POST, etc., here example uses GET)
        async with httpx.AsyncClient() as client:
            response = await client.get(full_url)
            # Return ComfyUI's response directly to frontend
            return response.json()

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Proxy request failed: {str(e)}")


@router.get("/knowledge/enabled")
async def get_enabled_knowledge():
    """
    Get list of enabled knowledge bases

    Returns:
        dict: Response containing list of enabled knowledge bases
    """
    try:
        knowledge_list = list_user_enabled_knowledge()
        return {"success": True, "data": knowledge_list, "count": len(knowledge_list)}
    except Exception as e:
        return {"success": False, "error": str(e), "data": []}


@router.get("/my_assets_dir_path")
async def get_my_assets_dir_path():
    """
    Get user's My Assets directory path

    Returns:
        dict: Response containing directory path
    """
    from services.config_service import FILES_DIR

    try:
        # Ensure directory exists
        os.makedirs(FILES_DIR, exist_ok=True)

        return {
            "success": True,
            "path": FILES_DIR,
            "message": "My Assets directory path retrieved successfully",
        }
    except Exception as e:
        return {"success": False, "error": str(e), "path": ""}
