import traceback
from typing import Dict
from langchain_core.tools import BaseTool
from models.tool_model import ToolInfo
from tools.comfy_dynamic import build_tool
from tools.write_plan import write_plan_tool
from tools.intelligent_headline_tool import enhanced_intelligent_headline_tool
from tools.overlay_text_on_image import overlay_text_on_image
from loguru import logger
from tools.generate_image_by_gpt_image_1_creativeforge import generate_image_by_gpt_image_1_creativeforge
from tools.generate_image_by_imagen_4_creativeforge import generate_image_by_imagen_4_creativeforge
from tools.generate_image_by_ideogram3_bal_creativeforge import (
    generate_image_by_ideogram3_bal_creativeforge,
)
from tools.generate_fintech_3d_icon import generate_fintech_3d_icon

from tools.generate_image_by_flux_1_1_pro_creativeforge import generate_image_by_flux_1_1_pro
from tools.generate_image_by_flux_kontext_pro_creativeforge import (
    generate_image_by_flux_kontext_pro_creativeforge,
)
from tools.generate_image_by_flux_kontext_max_creativeforge import (
    generate_image_by_flux_kontext_max_creativeforge,
)
from tools.generate_image_by_doubao_seedream_3_creativeforge import (
    generate_image_by_doubao_seedream_3_creativeforge,
)
from tools.generate_image_by_freepik_seedream_v4 import (
    generate_image_by_freepik_seedream_v4,
)
from tools.generate_video_by_seedance_v1_jaaz import generate_video_by_seedance_v1_jaaz
from tools.generate_video_by_kling_v2_jaaz import generate_video_by_kling_v2_jaaz
from tools.generate_video_by_hailuo_02_jaaz import generate_video_by_hailuo_02_jaaz
from tools.generate_video_by_veo3_google import generate_video_by_veo3_google
from tools.generate_video_by_veo3_fast_jaaz import generate_video_by_veo3_fast_jaaz
from tools.generate_video_by_sora_2 import generate_video_by_sora_2
from tools.generate_video_by_sora_2_pro import generate_video_by_sora_2_pro
from tools.generate_video_by_freepik import generate_video_by_freepik
from tools.generate_video_by_freepik_enhanced import generate_video_by_freepik_enhanced
from tools.generate_image_by_freepik_imagen3 import generate_image_by_freepik_imagen3
from tools.generate_video_by_freepik_kling_v2_5_pro import generate_video_by_freepik_kling_v2_5_pro
from tools.generate_video_by_freepik_minimax_hailuo_768p import generate_video_by_freepik_minimax_hailuo_768p
from tools.generate_video_by_freepik_minimax_hailuo_1080p import generate_video_by_freepik_minimax_hailuo_1080p
from tools.generate_image_by_freepik_gemini_2_5_flash import generate_image_by_freepik_gemini_2_5_flash
from tools.generate_image_by_google_gemini_2_5_flash import generate_image_by_google_gemini_2_5_flash
from tools.generate_image_by_google_gemini_3_pro import generate_image_by_google_gemini_3_pro
from tools.generate_video_by_freepik_wan_v2_2_720p import generate_video_by_freepik_wan_v2_2_720p
from tools.generate_video_by_freepik_wan_v2_2_580p import generate_video_by_freepik_wan_v2_2_580p
from tools.generate_video_by_freepik_wan_v2_2_480p import generate_video_by_freepik_wan_v2_2_480p
from tools.generate_image_by_qwen_image import generate_image_by_qwen_image
from tools.generate_image_by_recraft_v3 import generate_image_by_recraft_v3
# Google Replicate Image Models
from tools.generate_image_by_nano_banana_replicate import generate_image_by_nano_banana_replicate
from tools.generate_image_by_nano_banana_pro_replicate import generate_image_by_nano_banana_pro_replicate
from tools.generate_image_by_gemini_2_5_flash_image_replicate import generate_image_by_gemini_2_5_flash_image_replicate
from tools.generate_image_by_imagen_4_fast_replicate import generate_image_by_imagen_4_fast_replicate
from tools.generate_image_by_imagen_4_ultra_replicate import generate_image_by_imagen_4_ultra_replicate
from tools.generate_image_by_imagen_4_replicate import generate_image_by_imagen_4_replicate
from tools.generate_image_by_imagen_3_fast_replicate import generate_image_by_imagen_3_fast_replicate
from tools.generate_image_by_imagen_3_replicate import generate_image_by_imagen_3_replicate
from tools.generate_image_by_upscaler_replicate import generate_image_by_upscaler_replicate
# Google Replicate Video Models
from tools.generate_video_by_veo_3_fast_replicate import generate_video_by_veo_3_fast_replicate
from tools.generate_video_by_veo_3_replicate import generate_video_by_veo_3_replicate
from tools.generate_video_by_veo_2_replicate import generate_video_by_veo_2_replicate
from tools.generate_video_by_veo_3_1_fast_replicate import generate_video_by_veo_3_1_fast_replicate
from tools.generate_video_by_veo_3_1_replicate import generate_video_by_veo_3_1_replicate
# Minimax Replicate Video Models
from tools.generate_video_by_minimax_replicate import generate_video_by_minimax_replicate
# Bytedance Replicate Image Models
from tools.generate_image_by_seedream_4_replicate import generate_image_by_seedream_4_replicate
from tools.generate_image_by_dreamina_3_1_replicate import generate_image_by_dreamina_3_1_replicate
from tools.generate_image_by_seededit_3_replicate import generate_image_by_seededit_3_replicate
from tools.generate_image_by_bagel_replicate import generate_image_by_bagel_replicate
# Bytedance Replicate Video Models
from tools.generate_video_by_omni_human_1_5_replicate import generate_video_by_omni_human_1_5_replicate
from tools.generate_video_by_omni_human_replicate import generate_video_by_omni_human_replicate
from tools.generate_video_by_seedance_1_pro_replicate import generate_video_by_seedance_1_pro_replicate
from tools.generate_video_by_seedance_1_lite_replicate import generate_video_by_seedance_1_lite_replicate
from tools.consult_persuasion_techniques import consult_persuasion_techniques_tool
from tools.generate_sketch_description import generate_sketch_description_tool
from tools.generate_sketch_image import generate_sketch_image_tool
from tools.generate_campaign_concept import generate_campaign_concept_tool
from services.config_service import config_service
from services.db_service import db_service

TOOL_MAPPING: Dict[str, ToolInfo] = {
    "generate_image_by_gpt_image_1_creativeforge": {
        "display_name": "GPT Image 1",
        "type": "image",
        "provider": "openai",
        "tool_function": generate_image_by_gpt_image_1_creativeforge,
    },
    "generate_image_by_imagen_4_creativeforge": {
        "display_name": "Imagen 4",
        "type": "image",
        "provider": "google",
        "tool_function": generate_image_by_imagen_4_creativeforge,
    },
    "generate_fintech_3d_icon": {
        "display_name": "Fintech 3D Icon Designer",
        "type": "design",
        "provider": "creativeforge",
        "tool_function": generate_fintech_3d_icon,
    },
    "generate_image_by_ideogram3_bal_creativeforge": {
        "display_name": "Ideogram 3 Balanced",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_ideogram3_bal_creativeforge,
    },
    "generate_image_by_flux_1_1_pro": {
        "display_name": "Flux 1.1 Pro",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_flux_1_1_pro,
    },
    "generate_image_by_flux_kontext_pro_creativeforge": {
        "display_name": "Flux Kontext Pro",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_flux_kontext_pro_creativeforge,
    },
    "generate_image_by_flux_kontext_max_creativeforge": {
        "display_name": "Flux Kontext Max",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_flux_kontext_max_creativeforge,
    },
    "generate_image_by_doubao_seedream_3_creativeforge": {
        "display_name": "Doubao Seedream 3",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_doubao_seedream_3_creativeforge,
    },
    "generate_image_by_freepik_seedream_v4": {
        "display_name": "Freepik Seedream v4",
        "type": "image",
        "provider": "freepik",
        "tool_function": generate_image_by_freepik_seedream_v4,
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
    "generate_video_by_veo3_google": {
        "display_name": "Veo3 Google",
        "type": "video",
        "provider": "google",
        "tool_function": generate_video_by_veo3_google,
    },
    "generate_video_by_veo3_fast_jaaz": {
        "display_name": "Veo3 Fast",
        "type": "video",
        "provider": "creativeforge",
        "tool_function": generate_video_by_veo3_fast_jaaz,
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
    "generate_video_by_freepik_kling_v2_5_pro": {
        "display_name": "Freepik Kling v2.5 Pro",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik_kling_v2_5_pro,
    },
    "generate_video_by_freepik_minimax_hailuo_768p": {
        "display_name": "Freepik Minimax Hailuo 768p",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik_minimax_hailuo_768p,
    },
    "generate_video_by_freepik_minimax_hailuo_1080p": {
        "display_name": "Freepik Minimax Hailuo 1080p",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik_minimax_hailuo_1080p,
    },
    # System utility tools
    "overlay_text_on_image": {
        "display_name": "Overlay Text on Image",
        "type": "image",
        "provider": "system",
        "tool_function": overlay_text_on_image,
    },
    # Gemini 2.5 Flash Image
    "generate_image_by_freepik_gemini_2_5_flash": {
        "display_name": "Gemini 2.5 Flash (Freepik)",
        "type": "image",
        "provider": "freepik",
        "tool_function": generate_image_by_freepik_gemini_2_5_flash,
    },
    "generate_image_by_google_gemini_2_5_flash": {
        "display_name": "Gemini 2.5 Flash (Google)",
        "type": "image",
        "provider": "google",
        "tool_function": generate_image_by_google_gemini_2_5_flash,
    },
    "generate_image_by_google_gemini_3_pro": {
        "display_name": "Gemini 3 Pro (Google)",
        "type": "image",
        "provider": "google",
        "tool_function": generate_image_by_google_gemini_3_pro,
    },
    # Wan v2.2 Video
    "generate_video_by_freepik_wan_v2_2_720p": {
        "display_name": "Wan v2.2 720p",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik_wan_v2_2_720p,
    },
    "generate_video_by_freepik_wan_v2_2_580p": {
        "display_name": "Wan v2.2 580p",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik_wan_v2_2_580p,
    },
    "generate_video_by_freepik_wan_v2_2_480p": {
        "display_name": "Wan v2.2 480p",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik_wan_v2_2_480p,
    },
    # Replicate models
    "generate_image_by_qwen_image": {
        "display_name": "Qwen Image",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_qwen_image,
    },
    "generate_image_by_recraft_v3": {
        "display_name": "Recraft v3",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_recraft_v3,
    },
    # Google Replicate Image Models
    "generate_image_by_nano_banana_replicate": {
        "display_name": "Nano Banana",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_nano_banana_replicate,
    },
    "generate_image_by_nano_banana_pro_replicate": {
        "display_name": "Nano Banana Pro",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_nano_banana_pro_replicate,
    },
    "generate_image_by_gemini_2_5_flash_image_replicate": {
        "display_name": "Gemini 2.5 Flash Image",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_gemini_2_5_flash_image_replicate,
    },
    "generate_image_by_imagen_4_fast_replicate": {
        "display_name": "Imagen 4 Fast",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_imagen_4_fast_replicate,
    },
    "generate_image_by_imagen_4_ultra_replicate": {
        "display_name": "Imagen 4 Ultra",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_imagen_4_ultra_replicate,
    },
    "generate_image_by_imagen_4_replicate": {
        "display_name": "Imagen 4",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_imagen_4_replicate,
    },
    "generate_image_by_imagen_3_fast_replicate": {
        "display_name": "Imagen 3 Fast",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_imagen_3_fast_replicate,
    },
    "generate_image_by_imagen_3_replicate": {
        "display_name": "Imagen 3",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_imagen_3_replicate,
    },
    "generate_image_by_upscaler_replicate": {
        "display_name": "Google Upscaler",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_upscaler_replicate,
    },
    # Google Replicate Video Models
    "generate_video_by_veo_3_fast_replicate": {
        "display_name": "Veo 3 Fast",
        "type": "video",
        "provider": "replicate",
        "tool_function": generate_video_by_veo_3_fast_replicate,
    },
    "generate_video_by_veo_3_replicate": {
        "display_name": "Veo 3",
        "type": "video",
        "provider": "replicate",
        "tool_function": generate_video_by_veo_3_replicate,
    },
    "generate_video_by_veo_2_replicate": {
        "display_name": "Veo 2",
        "type": "video",
        "provider": "replicate",
        "tool_function": generate_video_by_veo_2_replicate,
    },
    "generate_video_by_veo_3_1_fast_replicate": {
        "display_name": "Veo 3.1 Fast",
        "type": "video",
        "provider": "replicate",
        "tool_function": generate_video_by_veo_3_1_fast_replicate,
    },
    "generate_video_by_veo_3_1_replicate": {
        "display_name": "Veo 3.1",
        "type": "video",
        "provider": "replicate",
        "tool_function": generate_video_by_veo_3_1_replicate,
    },
    "generate_video_by_minimax_replicate": {
        "display_name": "Minimax Video-01",
        "type": "video",
        "provider": "replicate",
        "tool_function": generate_video_by_minimax_replicate,
    },
    # Bytedance Replicate Image Models
    "generate_image_by_seedream_4_replicate": {
        "display_name": "Seedream 4",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_seedream_4_replicate,
    },
    "generate_image_by_dreamina_3_1_replicate": {
        "display_name": "Dreamina 3.1",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_dreamina_3_1_replicate,
    },
    "generate_image_by_seededit_3_replicate": {
        "display_name": "Seededit 3.0",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_seededit_3_replicate,
    },
    "generate_image_by_bagel_replicate": {
        "display_name": "Bagel",
        "type": "image",
        "provider": "replicate",
        "tool_function": generate_image_by_bagel_replicate,
    },
    # Bytedance Replicate Video Models
    "generate_video_by_omni_human_1_5_replicate": {
        "display_name": "Omni Human 1.5",
        "type": "video",
        "provider": "replicate",
        "tool_function": generate_video_by_omni_human_1_5_replicate,
    },
    "generate_video_by_omni_human_replicate": {
        "display_name": "Omni Human",
        "type": "video",
        "provider": "replicate",
        "tool_function": generate_video_by_omni_human_replicate,
    },
    "generate_video_by_seedance_1_pro_replicate": {
        "display_name": "Seedance 1 Pro",
        "type": "video",
        "provider": "replicate",
        "tool_function": generate_video_by_seedance_1_pro_replicate,
    },
    "generate_video_by_seedance_1_lite_replicate": {
        "display_name": "Seedance 1 Lite",
        "type": "video",
        "provider": "replicate",
        "tool_function": generate_video_by_seedance_1_lite_replicate,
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

        try:
            from tools.enhanced_big_ideas_tool import enhanced_big_ideas_tool
            self.tools["enhanced_big_ideas_generator"] = {
                "provider": "system",
                "tool_function": enhanced_big_ideas_tool,
            }
        except ImportError as e:
            logger.error(f"❌ Failed to register enhanced_big_ideas_generator tool: {e}")

        try:
            from tools.web_search_tool import web_search_tool
            self.tools["web_search"] = {
                "provider": "system",
                "tool_function": web_search_tool,
            }
        except ImportError as e:
            logger.error(f"❌ Failed to register web_search tool: {e}")

        try:
            self.tools["consult_persuasion_techniques"] = {
                "provider": "system",
                "tool_function": consult_persuasion_techniques_tool,
            }
        except ImportError as e:
            logger.error(f"❌ Failed to register consult_persuasion_techniques tool: {e}")

        try:
            self.tools["generate_sketch_description"] = {
                "provider": "system",
                "tool_function": generate_sketch_description_tool,
            }
        except ImportError as e:
            logger.error(f"❌ Failed to register generate_sketch_description tool: {e}")

        try:
            self.tools["generate_sketch_image"] = {
                "provider": "system",
                "tool_function": generate_sketch_image_tool,
            }
        except ImportError as e:
            logger.error(f"❌ Failed to register generate_sketch_image tool: {e}")

        try:
            self.tools["generate_campaign_concept"] = {
                "provider": "system",
                "tool_function": generate_campaign_concept_tool,
            }
        except ImportError as e:
            logger.error(f"❌ Failed to register generate_campaign_concept tool: {e}")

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
