from fastapi import APIRouter
from typing import List, Dict, Any
from fastapi import HTTPException
from fastapi import Request
from services.db_service import db_service

router = APIRouter(prefix="/api")

# Demo templates data - these would typically come from ComfyUI or a database
DEMO_TEMPLATES = [
    {
        "id": "axis_3d_generator",
        "name": "Axis 3D Generator",
        "description": "Your friendly-neighborhood 3D asset generator. Creates minimal, orthographic 3D icons in a sleek modern style",
        "category": "3D Generation",
        "thumbnail": "/api/serve_file?file_path=path/to/axis-3d.jpg",
        "model": "imagen-4",
        "provider": "google",
        "workflow": {
            "model": "imagen-4",
            "provider": "google",
            "prompt_template": "A minimal, orthographic 3D icon of {prompt}, in a sleek, modern style. Use a palette of vibrant red and polished metallic silver. The object should be isolated on a clean, white background with soft shadows, viewed from an angled perspective.",
            "negative_prompt": "",
            "prompt_placeholder": "Simply enter the object name (e.g., banana, laptop, chair)",
        },
    },
    {
        "id": "realistic_figure",
        "name": "Realistic Figure",
        "description": "Generate realistic 3D figures and action figures",
        "category": "3D Generation",
        "thumbnail": "/api/serve_file?file_path=path/to/realistic-figure.jpg",
        "workflow": {
            "model": "realistic-figure-model",
            "prompt_template": "A realistic figure of {subject} in {pose}",
            "negative_prompt": "blurry, low quality, distorted",
        },
    },
    {
        "id": "retro_landscape",
        "name": "Retro Landscape",
        "description": "Create vintage-style landscape illustrations",
        "category": "Landscape",
        "thumbnail": "/api/serve_file?file_path=path/to/retro-landscape.jpg",
        "workflow": {
            "model": "retro-landscape-model",
            "prompt_template": "A retro landscape featuring {scene}",
            "negative_prompt": "modern, contemporary, realistic",
        },
    },
    {
        "id": "colorful_magazine",
        "name": "Colorful Magazine",
        "description": "Vibrant magazine-style illustrations",
        "category": "Editorial",
        "thumbnail": "/api/serve_file?file_path=path/to/colorful-magazine.jpg",
        "workflow": {
            "model": "colorful-magazine-model",
            "prompt_template": "A colorful magazine cover featuring {subject}",
            "negative_prompt": "monochrome, dull, plain",
        },
    },
    {
        "id": "blue_soul",
        "name": "Blue Soul",
        "description": "Ethereal blue-themed artistic compositions",
        "category": "Artistic",
        "thumbnail": "/api/serve_file?file_path=path/to/blue-soul.jpg",
        "workflow": {
            "model": "blue-soul-model",
            "prompt_template": "A blue soul composition with {element}",
            "negative_prompt": "red, orange, warm colors",
        },
    },
    {
        "id": "ukiyo_e",
        "name": "Ukiyo-e",
        "description": "Traditional Japanese woodblock print style",
        "category": "Traditional",
        "thumbnail": "/api/serve_file?file_path=path/to/ukiyo-e.jpg",
        "workflow": {
            "model": "ukiyo-e-model",
            "prompt_template": "A ukiyo-e style print of {subject}",
            "negative_prompt": "modern, western, realistic",
        },
    },
    {
        "id": "chalkboard_drawing",
        "name": "Chalkboard Drawing",
        "description": "Hand-drawn chalkboard style illustrations",
        "category": "Hand-drawn",
        "thumbnail": "/api/serve_file?file_path=path/to/chalkboard-drawing.jpg",
        "workflow": {
            "model": "chalkboard-model",
            "prompt_template": "A chalkboard drawing of {subject}",
            "negative_prompt": "digital, clean, perfect lines",
        },
    },
    {
        "id": "colorful_lines",
        "name": "Colorful Lines",
        "description": "Abstract compositions with vibrant line work",
        "category": "Abstract",
        "thumbnail": "/api/serve_file?file_path=path/to/colorful-lines.jpg",
        "workflow": {
            "model": "colorful-lines-model",
            "prompt_template": "Colorful lines forming {subject}",
            "negative_prompt": "monochrome, realistic, photographic",
        },
    },
    {
        "id": "contrast_colors",
        "name": "Contrast Colors",
        "description": "High contrast color illustrations",
        "category": "Modern",
        "thumbnail": "/api/serve_file?file_path=path/to/contrast-colors.jpg",
        "workflow": {
            "model": "contrast-colors-model",
            "prompt_template": "A high contrast illustration of {subject}",
            "negative_prompt": "low contrast, muted colors, pastel",
        },
    },
]


@router.get("/list_templates")
async def list_templates() -> List[Dict[str, Any]]:
    """
    Get all available templates
    """
    return DEMO_TEMPLATES


@router.get("/templates/{template_id}")
async def get_template(template_id: str) -> Dict[str, Any]:
    """
    Get a specific template by ID
    """
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@router.post("/templates/{template_id}/apply")
async def apply_template(template_id: str, request: Request):
    """
    Apply a template to generate content
    Returns the formatted prompt and configuration for the frontend to execute
    """
    data = await request.json()
    user_prompt = data.get("prompt", "")
    
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    # Apply the template's prompt template
    workflow = template["workflow"]
    
    # Handle different template formats
    if "prompt" in workflow["prompt_template"]:
        # Use {prompt} placeholder
        final_prompt = workflow["prompt_template"].format(prompt=user_prompt)
    elif "subject" in workflow["prompt_template"]:
        # Use {subject} placeholder
        final_prompt = workflow["prompt_template"].format(subject=user_prompt)
    else:
        # Just append if no placeholder
        final_prompt = f"{workflow['prompt_template']} {user_prompt}"

    return {
        "template_id": template_id,
        "template_name": template["name"],
        "original_prompt": user_prompt,
        "final_prompt": final_prompt,
        "model": workflow.get("model", template.get("model")),
        "provider": workflow.get("provider", template.get("provider")),
        "negative_prompt": workflow.get("negative_prompt", ""),
        "workflow": workflow,
        "status": "ready",
    }


@router.get("/templates/{template_id}/gallery")
async def get_template_gallery(template_id: str, limit: int = 50, offset: int = 0):
    """
    Get gallery of images generated using this template
    """
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Fetch assets from database
    assets = await db_service.get_template_assets(template_id, limit, offset)
    total_count = await db_service.get_template_asset_count(template_id)
    
    return {
        "template_id": template_id,
        "template_name": template["name"],
        "total_count": total_count,
        "assets": assets,
        "limit": limit,
        "offset": offset,
    }
