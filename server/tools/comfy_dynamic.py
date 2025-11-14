"""
Dynamic registration of ComfyUI workflows as LangChain tools.

Importing this module will:
1. Query the local database for all stored ComfyUI workflows.
2. For each workflow, generate:
   • A Pydantic input schema reflecting its `inputs` definition.
   • An async LangChain `@tool` function that forwards the call to
     `db_service.run_comfy_workflow(...)`.
3. Expose all generated tool callables in `DYNAMIC_COMFY_TOOLS`
   so the agent can do:

       from server.tools.comfy_dynamic import DYNAMIC_COMFY_TOOLS
       tools = [..., *DYNAMIC_COMFY_TOOLS]

If `run_comfy_workflow` is not yet implemented it will still work
(actually return a stub dict) so callers won't crash.
"""

from __future__ import annotations

import json
import os
import random
import time
import traceback
from io import BytesIO
from typing import Annotated, Any, Dict, List, Optional
from common import DEFAULT_PORT
from .utils.image_canvas_utils import (
    generate_file_id,
    generate_new_image_element,
)
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import InjectedToolCallId, tool, BaseTool
from pydantic import BaseModel, Field, create_model
from routers.comfyui_execution import upload_image
from services.config_service import FILES_DIR, config_service, IMAGE_FORMATS
from services.db_service import db_service
from services.websocket_service import broadcast_session_update, send_to_websocket

from .utils.comfyui import ComfyUIWorkflowRunner
from tools.video_generation.video_canvas_utils import generate_new_video_element
from utils.logger_config import logger


def _python_type(param_type: str, default: Any):
    """Map simple param types to Python types."""
    if param_type == "number":
        # choose int vs float based on default value presence
        if isinstance(default, int):
            return int
        return float
    if param_type == "boolean" or param_type == "bool":
        return bool
    # Treat unknown / string / image / file / path all as str
    return str


def _build_input_schema(wf: Dict[str, Any]) -> type[BaseModel]:
    """
    Build a Pydantic model named '<WorkflowName>Input' from workflow['inputs'].
    The `inputs` column is stored in DB as JSON text -> parse first.
    """
    try:
        input_defs: List[Dict[str, Any]] = (
            wf["inputs"] if isinstance(wf["inputs"], list) else json.loads(wf["inputs"])
        )
    except Exception:
        # fall back to empty model if bad schema
        input_defs = []

    fields: Dict[str, tuple] = {}
    for param in input_defs:
        name = param.get("name")
        if not name:
            continue
        py_t = _python_type(param.get("type"), param.get("default_value"))
        default_val = param.get("default_value")
        desc = param.get("description", "")
        is_required = param.get("required", False)

        if is_required:
            desc = f"Required. {desc}"
            fields[name] = (py_t, Field(description=desc))
        else:
            desc = f"Optional. {desc}"
            fields[name] = (
                Optional[py_t],
                Field(default=default_val, description=desc),
            )
    # add a tool_call_id - fix the field definition format
    fields["tool_call_id"] = (
        Annotated[str, InjectedToolCallId],
        Field(description="Tool call identifier"),
    )

    model_name = f"{wf['name'].title().replace(' ', '')}InputSchema"
    return create_model(model_name, __base__=BaseModel, **fields)


def build_tool(wf: Dict[str, Any]) -> BaseTool:
    """Return an @tool function for the given workflow record."""
    input_schema = _build_input_schema(wf)

    @tool(
        wf["name"],
        description=wf.get("description") or f"Run ComfyUI workflow {wf['id']}",
        args_schema=input_schema,
    )
    async def _run(
        config: RunnableConfig,
        tool_call_id: Annotated[str, InjectedToolCallId],
        **kwargs,
    ) -> str:
        """
        code to call comfyui generating image.
        """
        logger.debug(f"🛠️ tool_call_id: {tool_call_id}")
        ctx = config.get("configurable", {})
        canvas_id = ctx.get("canvas_id", "")
        session_id = ctx.get("session_id", "")
        logger.debug(f"🛠️canvas_id: {canvas_id}, session_id: {session_id}")
        # Inject the tool call id into the context
        ctx["tool_call_id"] = tool_call_id
        api_url = str(
            config_service.app_config.get("comfyui", {}).get("url", "")
        ).rstrip("/")

        # if there's image, upload it!
        # First, let's filter all values endswith .jpg .png etc

        required_data = dict(kwargs)
        for key, value in required_data.items():
            if isinstance(value, str) and value.lower().endswith(IMAGE_FORMATS):
                # Image!
                # Extract filename from potential API path like "/api/file/filename.png"
                if "/" in value:
                    filename = value.split("/")[
                        -1
                    ]  # Get the last part after the last "/"
                else:
                    filename = value
                image_path = os.path.join(FILES_DIR, filename)
                if not os.path.exists(image_path):
                    continue
                with open(image_path, "rb") as image_file:
                    image_bytes = image_file.read()
                image_stream = BytesIO(image_bytes)
                image_name = await upload_image(image_stream, api_url, filename)
                required_data[key] = image_name

        workflow_dict = await db_service.get_comfy_workflow(wf["id"])

        try:
            input_defs: List[Dict[str, Any]] = (
                wf["inputs"]
                if isinstance(wf["inputs"], list)
                else json.loads(wf["inputs"])
            )
        except Exception:
            input_defs = []

        for param in input_defs:
            param_name = param.get("name")
            node_id = param.get("node_id")
            node_input_name = param.get("node_input_name")

            if not (param_name and node_id and node_input_name):
                continue

            if param_name in required_data:
                value = required_data[param_name]
                if node_id in workflow_dict:
                    node_inputs = workflow_dict[node_id].get("inputs", {})
                    if node_input_name in node_inputs:
                        node_inputs[node_input_name] = value

        # Process seed if has seed
        # Changed to directly traverse node inputs to detect seed field, replacing string matching
        seed_nodes = []
        for node_id, node in workflow_dict.items():
            if "seed" in node.get(
                "inputs", {}
            ):  # Directly check if the node input has a seed field
                seed_nodes.append(
                    node_id
                )  # Collect all nodes containing seed, without removing break

        if len(seed_nodes) > 0:  # Only execute when there is a seed node
            for node_id in seed_nodes:
                # Use a larger random range (0 to 2^32-1 more common seed range)
                workflow_dict[node_id]["inputs"]["seed"] = random.randint(
                    1, (1 << 32) - 1
                )

        try:
            generator = ComfyUIWorkflowRunner(workflow_dict, api_url)
            extra_kwargs = {}
            extra_kwargs["ctx"] = ctx

            outputs = await generator.generate(**extra_kwargs)
            # if outputs is not a list of list, make it a list of list
            if not isinstance(outputs, list) or (
                outputs and not isinstance(outputs[0], (list, tuple))
            ):
                outputs = [outputs]

            # update the canvas data, add the new image element
            canvas_data = await db_service.get_canvas_data(canvas_id)
            if "data" not in canvas_data:
                canvas_data["data"] = {}
            if "elements" not in canvas_data["data"]:
                canvas_data["data"]["elements"] = []
            if "files" not in canvas_data["data"]:
                canvas_data["data"]["files"] = {}

            generated_files_info = []

            for output in outputs:
                mime_type, width, height, filename = output
                file_id = generate_file_id()

                # Upload to Supabase Storage if available (similar to video/image upload)
                storage_url = None
                supabase_available = False
                
                try:
                    from services.config_service import FILES_DIR
                    from services.storage_service import storage_service
                    
                    # Read file content for Supabase upload
                    file_path = os.path.join(FILES_DIR, filename)
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as f:
                            file_data_bytes = f.read()
                        
                        # Upload to Supabase Storage with directory structure
                        # Use application/octet-stream for video files as Supabase doesn't support video/mp4
                        upload_content_type = "application/octet-stream" if mime_type.startswith("video/") else mime_type
                        storage_url = await storage_service.upload_file(
                            filename,
                            file_data_bytes,
                            content_type=upload_content_type,
                            directory="canvases"  # Organized in canvases/ directory
                        )
                        supabase_available = True
                        logger.info(f"✅ Uploaded ComfyUI {mime_type} to Supabase Storage: {storage_url}")
                except Exception as e:
                    logger.warning(f"⚠️ Supabase Storage unavailable for ComfyUI file: {e}")
                    # Fallback to local storage (only works in development)
                
                # ✅ FIX: Build URL - prioritize Supabase URL, reject CDN URLs
                from utils.url_utils import is_supabase_url, validate_and_force_supabase_url
                
                if supabase_available and storage_url:
                    # Validate and force Supabase URL using utility function
                    primary_url = validate_and_force_supabase_url(
                        storage_url,
                        filename,
                        storage_service,
                        fallback_to_relative=False
                    )
                    if is_supabase_url(primary_url):
                        logger.debug(f"📦 Using Supabase Storage URL for ComfyUI file (globally accessible)")
                    else:
                        logger.info(f"✅ Constructed Supabase URL: {primary_url[:100]}...")
                else:
                    # Use relative URL instead of localhost (prevents Mixed Content errors)
                    primary_url = f'/api/file/{filename}'
                    logger.debug(f"📁 Using local storage for ComfyUI file (development mode)")

                file_data = {
                    "mimeType": mime_type,
                    "id": file_id,
                    "dataURL": primary_url,  # Use Supabase URL if available, local as fallback
                    "created": int(time.time() * 1000),
                }

                # Pass the current canvas_data to the element generation function
                if mime_type.startswith("image"):
                    new_element = await generate_new_image_element(
                        canvas_id,
                        file_id,
                        {
                            "width": width,
                            "height": height,
                        },
                        canvas_data=canvas_data.get("data", {}),
                    )
                else:
                    new_element = await generate_new_video_element(
                        canvas_id,
                        file_id,
                        {
                            "width": width,
                            "height": height,
                        },
                        canvas_data=canvas_data.get("data", {}),
                    )
                    # Ensure video elements are properly typed as embeddable
                    new_element["type"] = "embeddable"

                # Set element link to the actual URL (Supabase or local)
                new_element["link"] = primary_url

                canvas_data["data"]["elements"].append(new_element)
                canvas_data["data"]["files"][file_id] = file_data

                generated_files_info.append(
                    {
                        "element": new_element,
                        "file": file_data,
                        "url": primary_url,  # Use Supabase URL if available
                        "mime_type": mime_type,
                        "filename": filename,
                    }
                )

            await db_service.save_canvas_data(
                canvas_id, json.dumps(canvas_data["data"])
            )

            for file_info in generated_files_info:
                if file_info["mime_type"].startswith("image"):
                    await broadcast_session_update(
                        session_id,
                        canvas_id,
                        {
                            "type": "image_generated",
                            "element": file_info["element"],
                            "file": file_info["file"],
                            "image_url": file_info["url"],
                        },
                    )
                else:
                    await broadcast_session_update(
                        session_id,
                        canvas_id,
                        {
                            "type": "video_generated",
                            "session_id": session_id,
                            "canvas_id": canvas_id,
                            "element": file_info["element"],
                            "file": file_info["file"],
                            "video_url": file_info["url"],
                        },
                    )

            # Create a markdown string for all the generated files
            markdown_images = []
            for file_info in generated_files_info:
                markdown_images.append(
                    f"![id: {file_info['filename']}]({file_info['url']})"
                )

            return f"workflow executed successfully {', '.join(markdown_images)}"

        except Exception as e:
            logger.error(f"Error generating image: {str(e)}")
            logger.exception("Full exception details:")
            await send_to_websocket(session_id, {"type": "error", "error": str(e)})
            return f"image generation failed: {str(e)}"

    return _run
