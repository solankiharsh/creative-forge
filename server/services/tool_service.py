import traceback
from typing import Dict
from langchain_core.tools import BaseTool
from models.tool_model import ToolInfo
from tools.comfy_dynamic import build_tool
from tools.write_plan import write_plan_tool
from tools.intelligent_headline_tool import enhanced_intelligent_headline_tool
from tools.enhanced_image_generation_tool import enhanced_image_generation_tool
from loguru import logger
from tools.generate_image_by_gpt_image_1_jaaz import generate_image_by_gpt_image_1_jaaz
from tools.generate_image_by_imagen_4_jaaz import generate_image_by_imagen_4_jaaz
from tools.generate_image_by_imagen_4_replicate import (
    generate_image_by_imagen_4_replicate,
)
from tools.generate_image_by_ideogram3_bal_jaaz import (
    generate_image_by_ideogram3_bal_jaaz,
)
from tools.generate_fintech_3d_icon import generate_fintech_3d_icon

# from tools.generate_image_by_flux_1_1_pro import generate_image_by_flux_1_1_pro
from tools.generate_image_by_flux_kontext_pro_jaaz import (
    generate_image_by_flux_kontext_pro_jaaz,
)
from tools.generate_image_by_flux_kontext_pro_replicate import (
    generate_image_by_flux_kontext_pro_replicate,
)
from tools.generate_image_by_flux_kontext_max_jaaz import (
    generate_image_by_flux_kontext_max,
)
from tools.generate_image_by_flux_kontext_max_replicate import (
    generate_image_by_flux_kontext_max_replicate,
)
from tools.generate_image_by_doubao_seedream_3_jaaz import (
    generate_image_by_doubao_seedream_3_jaaz,
)
from tools.generate_image_by_freepik_seedream_v4 import (
    generate_image_by_freepik_seedream_v4,
)
from tools.generate_image_by_doubao_seedream_3_volces import (
    generate_image_by_doubao_seedream_3_volces,
)
from tools.generate_image_by_doubao_seededit_3_volces import (
    edit_image_by_doubao_seededit_3_volces,
)
from tools.generate_video_by_seedance_v1_jaaz import generate_video_by_seedance_v1_jaaz
from tools.generate_video_by_seedance_v1_pro_volces import (
    generate_video_by_seedance_v1_pro_volces,
)
from tools.generate_video_by_seedance_v1_lite_volces import (
    generate_video_by_seedance_v1_lite_t2v,
    generate_video_by_seedance_v1_lite_i2v,
)
from tools.generate_video_by_kling_v2_jaaz import generate_video_by_kling_v2_jaaz
from tools.generate_image_by_recraft_v3_replicate import (
    generate_image_by_recraft_v3_replicate,
)
from tools.generate_video_by_hailuo_02_jaaz import generate_video_by_hailuo_02_jaaz
from tools.generate_video_by_veo3_google import generate_video_by_veo3_google
from tools.generate_video_by_sora_2 import generate_video_by_sora_2
from tools.generate_video_by_sora_2_pro import generate_video_by_sora_2_pro
from tools.generate_video_by_freepik import generate_video_by_freepik
from tools.generate_video_by_freepik_enhanced import generate_video_by_freepik_enhanced
from tools.generate_image_by_freepik_imagen3 import generate_image_by_freepik_imagen3
from tools.generate_image_by_midjourney_jaaz import generate_image_by_midjourney_jaaz
from tools.generate_image_by_midjourney_enhanced import (
    generate_image_by_midjourney_enhanced,
    generate_midjourney_variations,
    upscale_midjourney_image,
)
from services.config_service import config_service
from services.db_service import db_service

TOOL_MAPPING: Dict[str, ToolInfo] = {
    "generate_image_by_gpt_image_1_jaaz": {
        "display_name": "GPT Image 1",
        "type": "image",
        "provider": "openai",
        "tool_function": generate_image_by_gpt_image_1_jaaz,
    },
    "generate_image_by_imagen_4_jaaz": {
        "display_name": "Imagen 4",
        "type": "image",
        "provider": "google",
        "tool_function": generate_image_by_imagen_4_jaaz,
    },
    "generate_fintech_3d_icon": {
        "display_name": "Fintech 3D Icon Designer",
        "type": "design",
        "provider": "creativeforge",
        "tool_function": generate_fintech_3d_icon,
    },
    "generate_image_by_ideogram3_bal_jaaz": {
        "display_name": "Ideogram 3 Balanced",
        "type": "image",
        "provider": "creativeforge",
        "tool_function": generate_image_by_ideogram3_bal_jaaz,
    },
    # "generate_image_by_flux_1_1_pro_jaaz": {
    #     "display_name": "Flux 1.1 Pro",
    #     "type": "image",
    #     "provider": "creativeforge",
    #     "tool_function": generate_image_by_flux_1_1_pro,
    # },
    "generate_image_by_flux_kontext_pro_jaaz": {
        "display_name": "Flux Kontext Pro",
        "type": "image",
        "provider": "creativeforge",
        "tool_function": generate_image_by_flux_kontext_pro_jaaz,
    },
    "generate_image_by_flux_kontext_max_jaaz": {
        "display_name": "Flux Kontext Max",
        "type": "image",
        "provider": "creativeforge",
        "tool_function": generate_image_by_flux_kontext_max,
    },
    "generate_image_by_midjourney_jaaz": {
        "display_name": "Midjourney",
        "type": "image",
        "provider": "creativeforge",
        "tool_function": generate_image_by_midjourney_jaaz,
    },
    "generate_image_by_midjourney_enhanced": {
        "display_name": "Midjourney Enhanced",
        "type": "image",
        "provider": "creativeforge",
        "tool_function": generate_image_by_midjourney_enhanced,
    },
    "generate_midjourney_variations": {
        "display_name": "Midjourney Variations",
        "type": "image",
        "provider": "creativeforge",
        "tool_function": generate_midjourney_variations,
    },
    "upscale_midjourney_image": {
        "display_name": "Midjourney Upscale",
        "type": "image",
        "provider": "creativeforge",
        "tool_function": upscale_midjourney_image,
    },
    "generate_image_by_doubao_seedream_3_jaaz": {
        "display_name": "Doubao Seedream 3 (Freepik)",
        "type": "image",
        "provider": "creativeforge",
        "tool_function": generate_image_by_doubao_seedream_3_jaaz,
    },
    "generate_image_by_freepik_seedream_v4": {
        "display_name": "Freepik Seedream v4",
        "type": "image",
        "provider": "freepik",
        "tool_function": generate_image_by_freepik_seedream_v4,
    },
    "generate_image_by_doubao_seedream_3_volces": {
        "display_name": "Doubao Seedream 3 by volces",
        "type": "image",
        "provider": "volces",
        "tool_function": generate_image_by_doubao_seedream_3_volces,
    },
    "edit_image_by_doubao_seededit_3_volces": {
        "display_name": "Doubao Seededit 3 by volces",
        "type": "image",
        "provider": "volces",
        "tool_function": edit_image_by_doubao_seededit_3_volces,
    },
    "generate_video_by_seedance_v1_jaaz": {
        "display_name": "Doubao Seedance v1",
        "type": "video",
        "provider": "creativeforge",
        "tool_function": generate_video_by_seedance_v1_jaaz,
    },
    "generate_video_by_hailuo_02_jaaz": {
        "display_name": "Hailuo 02",
        "type": "video",
        "provider": "creativeforge",
        "tool_function": generate_video_by_hailuo_02_jaaz,
    },
    "generate_video_by_kling_v2_jaaz": {
        "display_name": "Kling v2.1 Standard",
        "type": "video",
        "provider": "creativeforge",
        "tool_function": generate_video_by_kling_v2_jaaz,
    },
    "generate_video_by_seedance_v1_pro_volces": {
        "display_name": "Doubao Seedance v1 by volces",
        "type": "video",
        "provider": "volces",
        "tool_function": generate_video_by_seedance_v1_pro_volces,
    },
    "generate_video_by_seedance_v1_lite_volces_t2v": {
        "display_name": "Doubao Seedance v1 lite(text-to-video)",
        "type": "video",
        "provider": "volces",
        "tool_function": generate_video_by_seedance_v1_lite_t2v,
    },
    "generate_video_by_seedance_v1_lite_i2v_volces": {
        "display_name": "Doubao Seedance v1 lite(images-to-video)",
        "type": "video",
        "provider": "volces",
        "tool_function": generate_video_by_seedance_v1_lite_i2v,
    },
    "generate_video_by_veo3_google": {
        "display_name": "Veo3 Google",
        "type": "video",
        "provider": "google",
        "tool_function": generate_video_by_veo3_google,
    },
    "generate_video_by_sora_2": {
        "display_name": "Sora 2",
        "type": "video",
        "provider": "openai",
        "tool_function": generate_video_by_sora_2,
    },
    "generate_video_by_sora_2_pro": {
        "display_name": "Sora 2 Pro",
        "type": "video",
        "provider": "openai",
        "tool_function": generate_video_by_sora_2_pro,
    },
    "generate_video_by_freepik": {
        "display_name": "Freepik Video Animate",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik,
    },
    "generate_image_by_freepik_imagen3": {
        "display_name": "Freepik Imagen3",
        "type": "image",
        "provider": "freepik",
        "tool_function": generate_image_by_freepik_imagen3,
    },
    "generate_video_by_freepik_enhanced": {
        "display_name": "Freepik Video Enhanced",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik_enhanced,
    },
    # ---------------
    # Replicate Tools
    # ---------------
    "generate_image_by_imagen_4_replicate": {
        "display_name": "Imagen 4",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_imagen_4_replicate,
    },
    "generate_image_by_recraft_v3_replicate": {
        "display_name": "Recraft v3",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_recraft_v3_replicate,
    },
    "generate_image_by_flux_kontext_pro_replicate": {
        "display_name": "Flux Kontext Pro",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_flux_kontext_pro_replicate,
    },
    "generate_image_by_flux_kontext_max_replicate": {
        "display_name": "Flux Kontext Max",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_flux_kontext_max_replicate,
    },
}


class ToolService:
    def __init__(self):
        self.tools: Dict[str, ToolInfo] = {}
        self._register_required_tools()

    def _register_required_tools(self):
        """Register required tools"""
        try:
            self.tools["write_plan"] = {
                "provider": "system",
                "tool_function": write_plan_tool,
            }
        except ImportError as e:
            logger.error(f"❌ Failed to register required tools write_plan: {e}")

        try:
            self.tools["enhanced_intelligent_headline_tool"] = {
                "provider": "system",
                "tool_function": enhanced_intelligent_headline_tool,
            }
        except ImportError as e:
            logger.error(f"❌ Failed to register required tools enhanced_intelligent_headline_tool: {e}")

        # Temporarily disable enhanced_image_generation_tool to debug "Thinking..." issue
        # try:
        #     self.tools["enhanced_image_generation_tool"] = {
        #         "provider": "system",
        #         "tool_function": enhanced_image_generation_tool,
        #     }
        # except ImportError as e:
        #     print(f"❌ Failed to register required tools enhanced_image_generation_tool: {e}")

    def register_tool(self, tool_id: str, tool_info: ToolInfo):
        """Register a single tool"""
        if tool_id in self.tools:
            logger.debug(f"🔄 TOOL ALREADY REGISTERED: {tool_id}")
            return

        self.tools[tool_id] = tool_info

    # TODO: Check if there will be racing conditions when server just starting up but tools are not ready yet.
    async def initialize(self):
        self.clear_tools()
        try:
            logger.info("Initializing tool service")
            registered_providers = []
            skipped_providers = []
            
            for provider_name, provider_config in config_service.app_config.items():
                # Register all tools by api provider with api key
                has_api_key = bool(provider_config.get("api_key", ""))
                
                if has_api_key:
                    tools_registered = 0
                    for tool_id, tool_info in TOOL_MAPPING.items():
                        if tool_info.get("provider") == provider_name:
                            self.register_tool(tool_id, tool_info)
                            tools_registered += 1
                    
                    if tools_registered > 0:
                        registered_providers.append(f"{provider_name} ({tools_registered} tools)")
                        logger.info(f"Registered {tools_registered} tools for provider: {provider_name}")
                else:
                    # Count how many tools would be available for this provider
                    available_tools = sum(1 for tool_info in TOOL_MAPPING.values() 
                                        if tool_info.get("provider") == provider_name)
                    if available_tools > 0:
                        skipped_providers.append(f"{provider_name} ({available_tools} tools)")
            
            # Log summary
            if registered_providers:
                logger.info(f"Successfully registered providers: {', '.join(registered_providers)}")
            
            if skipped_providers:
                logger.warning(f"Skipped providers (no API key): {', '.join(skipped_providers)}")
                logger.warning("Configure these providers in Settings to enable their tools")
            
            # Register ComfyUI workflow tools
            if config_service.app_config.get("comfyui", {}).get("url", ""):
                # await register_comfy_tools()  # Temporarily disabled
                pass
                
            logger.info(f"Tool service initialization complete. Total tools registered: {len(self.tools)}")
        except Exception as e:
            logger.error(f"Failed to initialize tool service: {e}")
            traceback.print_exc()

    def get_tool(self, tool_name: str) -> BaseTool | None:
        tool_info = self.tools.get(tool_name)
        return tool_info.get("tool_function") if tool_info else None

    def remove_tool(self, tool_id: str):
        self.tools.pop(tool_id)

    def get_all_tools(self) -> Dict[str, ToolInfo]:
        return self.tools.copy()

    def clear_tools(self):
        self.tools.clear()
        # Re-register required tools
        self._register_required_tools()


tool_service = ToolService()


async def register_comfy_tools() -> Dict[str, BaseTool]:
    """
    Fetch all workflows from DB and build tool callables.
    Run inside the current event loop.
    """
    dynamic_comfy_tools: Dict[str, BaseTool] = {}
    try:
        workflows = await db_service.list_comfy_workflows()
    except Exception as exc:  # pragma: no cover
        logger.error(f"[comfy_dynamic] Failed to list comfy workflows: {exc}")
        logger.exception("Full exception details:")
        return {}

    for wf in workflows:
        try:
            tool_fn = build_tool(wf)
            # Export with a unique python identifier so that `dir(module)` works
            unique_name = f"comfyui_{wf['name']}"
            dynamic_comfy_tools[unique_name] = tool_fn
            tool_service.register_tool(
                unique_name,
                {
                    "provider": "comfyui",
                    "tool_function": tool_fn,
                    "display_name": wf["name"],
                    # TODO: Add comfyui workflow type! Not hardcoded!
                    "type": "image",
                },
            )
        except Exception as exc:  # pragma: no cover
            logger.error(
                f"[comfy_dynamic] Failed to create tool for workflow {wf.get('id')}: {exc}"
            )
            logger.exception("Full exception details:")

    return dynamic_comfy_tools
