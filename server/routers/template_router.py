from fastapi import APIRouter, Request, HTTPException
from typing import Dict, Any, List
from pydantic import BaseModel
from nanoid import generate as nanoid_generate
import asyncio

router = APIRouter(prefix="/api/templates")

# Demo templates - in production, these would come from a database
DEMO_TEMPLATES = [
    {
        "id": "3d_generator",
        "name": "3D Generator",
        "description": "Your friendly 3D asset generator. Simply describe an object, and we'll craft a unique 3D icon for you in our signature red and silver style. Optionally upload up to 3 reference images.",
        "category": "3D Generation",
        "thumbnail": "/api/serve_file?file_path=3d_icon.png",
        "model": "gemini-2.5-flash-image-preview",
        "provider": "gemini",
        "workflow": {
            "model": "gemini-2.5-flash-image-preview",
            "provider": "gemini",
            "prompt_template": "A minimal, orthographic 3D icon of {prompt}, in a sleek, modern style. Use a palette of vibrant red and polished metallic silver. The object should be isolated on a clean, white background with soft shadows, viewed from an angled perspective.",
            "negative_prompt": "",
            "prompt_placeholder": "Enter object name or concept (e.g., dollar sign, bitcoin symbol, shield, trophy)",
            "supports_input_images": True,
            "max_input_images": 3,
        },
    },
]


class GenerateTemplateAssetRequest(BaseModel):
    prompt: str


@router.get("/list_templates")
async def list_templates():
    """Get all available templates"""
    return DEMO_TEMPLATES


@router.get("/{template_id}")
async def get_template(template_id: str):
    """Get a specific template by ID"""
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@router.post("/{template_id}/apply")
async def apply_template(template_id: str, request: Request):
    """Apply a template to format a prompt"""
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    data = await request.json()
    user_prompt = data.get("prompt", "")
    
    if not user_prompt:
        raise HTTPException(status_code=400, detail="Prompt is required")
    
    # Get the workflow configuration
    workflow = template.get("workflow", {})
    prompt_template = workflow.get("prompt_template", "{prompt}")
    
    # Format the prompt by replacing placeholder
    # Support both {prompt} and {subject} placeholders
    if "{prompt}" in prompt_template:
        final_prompt = prompt_template.replace("{prompt}", user_prompt)
    elif "{subject}" in prompt_template:
        final_prompt = prompt_template.replace("{subject}", user_prompt)
    else:
        final_prompt = f"{prompt_template} {user_prompt}"
    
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


@router.post("/{template_id}/generate")
async def generate_template_asset(template_id: str, request: Request):
    """
    Generate a single image from template and auto-save to gallery.
    Supports up to 3 input images for Gemini 2.5 Flash Image.
    """
    from services.db_service import db_service
    from tools.utils.image_generation_core import generate_image_with_provider
    from services.config_service import FILES_DIR
    import os
    
    # Get template
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Parse request
    data = await request.json()
    user_prompt = data.get("prompt", "")
    input_images = data.get("input_images", [])  # List of image file paths or base64
    
    if not user_prompt:
        raise HTTPException(status_code=400, detail="Prompt is required")
    
    # Validate input images (max 3 for Gemini)
    if input_images and len(input_images) > 3:
        raise HTTPException(status_code=400, detail="Maximum 3 input images allowed")
    
    # Apply template to format prompt
    workflow = template.get("workflow", {})
    prompt_template = workflow.get("prompt_template", "{prompt}")
    
    if "{prompt}" in prompt_template:
        final_prompt = prompt_template.replace("{prompt}", user_prompt)
    elif "{subject}" in prompt_template:
        final_prompt = prompt_template.replace("{subject}", user_prompt)
    else:
        final_prompt = f"{prompt_template} {user_prompt}"
    
    # Get model and provider info
    provider = workflow.get("provider", template.get("provider", "google"))
    model = workflow.get("model", template.get("model", "imagen-4"))
    aspect_ratio = workflow.get("aspect_ratio", "1:1")
    
    try:
        # Generate IDs for tracking
        asset_id = nanoid_generate()
        canvas_id = f"template_{template_id}_{asset_id}"
        session_id = f"session_{asset_id}"
        
        # Create canvas with template metadata for filtering
        template_metadata = {
            "template_id": template_id,
            "template_name": template["name"],
            "original_prompt": user_prompt,
            "final_prompt": final_prompt,
            "provider": provider,
            "model": model,
        }
        await db_service.create_canvas(
            canvas_id,
            f"{template['name']}: {user_prompt[:50]}",
            template_metadata
        )
        
        # Trigger image generation
        print(f"🎨 Generating: {user_prompt}")
        if input_images:
            print(f"   📷 Using {len(input_images)} input images")
        result_message = await generate_image_with_provider(
            canvas_id=canvas_id,
            session_id=session_id,
            provider=provider,
            model=model,
            prompt=final_prompt,
            aspect_ratio=aspect_ratio,
            input_images=input_images if input_images else None,
        )
        
        # Extract filename
        import re
        filename_match = re.search(r'image_id: ([^\]]+)', result_message)
        if not filename_match:
            raise Exception("Failed to extract filename from generation result")
        
        filename = filename_match.group(1)
        
        # Get image dimensions
        file_path = os.path.join(FILES_DIR, filename)
        width, height = 1024, 1024  # Default
        
        # Auto-save to gallery
        await db_service.save_template_asset(
            asset_id=asset_id,
            template_id=template_id,
            template_name=template["name"],
            file_path=filename,
            original_prompt=user_prompt,
            final_prompt=final_prompt,
            model=model,
            provider=provider,
            canvas_id=canvas_id,
            session_id=session_id,
            file_type='image',
            thumbnail_path=None,
            width=width,
            height=height
        )
        
        print(f"✅ Generated and saved: {filename}")
        
        return {
            "status": "success",
            "template_id": template_id,
            "template_name": template["name"],
            "original_prompt": user_prompt,
            "final_prompt": final_prompt,
            "asset_id": asset_id,
            "filename": filename,
            "url": f"/api/serve_file?file_path={filename}",
            "provider": provider,
            "model": model,
            "message": "Image generated and saved to gallery",
        }
        
    except Exception as e:
        print(f"❌ Error generating template asset: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to generate image: {str(e)}")


@router.post("/{template_id}/save")
async def save_template_variations(template_id: str, request: Request):
    """
    Save selected variations to the gallery (template_assets table).
    """
    from services.db_service import db_service
    from services.config_service import FILES_DIR
    import os
    
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    data = await request.json()
    selected_variations = data.get("selected_variations", [])
    
    if not selected_variations:
        return {"status": "success", "saved_count": 0, "message": "No variations selected"}
    
    saved_assets = []
    
    for variation in selected_variations:
        try:
            asset_id = nanoid_generate()
            filename = variation.get("filename")
            original_prompt = variation.get("original_prompt")
            final_prompt = variation.get("final_prompt")
            
            # Get image dimensions
            file_path = os.path.join(FILES_DIR, filename)
            width, height = 1024, 1024  # Default, could read from file
            
            # Save to template_assets table
            await db_service.save_template_asset(
                asset_id=asset_id,
                template_id=template_id,
                template_name=template["name"],
                file_path=filename,
                original_prompt=original_prompt,
                final_prompt=final_prompt,
                model=template.get("model", "imagen-4"),
                provider=template.get("provider", "google"),
                canvas_id=None,
                session_id=None,
                file_type='image',
                thumbnail_path=None,
                width=width,
                height=height
            )
            
            saved_assets.append({
                "asset_id": asset_id,
                "filename": filename,
            })
            print(f"✅ Saved variation to gallery: {filename}")
            
        except Exception as e:
            print(f"⚠️  Failed to save variation: {e}")
            continue
    
    return {
        "status": "success",
        "saved_count": len(saved_assets),
        "saved_assets": saved_assets,
        "message": f"Saved {len(saved_assets)} variations to gallery",
    }


@router.get("/{template_id}/gallery")
async def get_template_gallery(template_id: str, limit: int = 50, offset: int = 0):
    """Get all assets generated from a specific template"""
    from services.db_service import db_service
    
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Get assets from database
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
