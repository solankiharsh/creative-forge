from fastapi import APIRouter, Request, HTTPException
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from nanoid import generate as nanoid_generate
import asyncio
import json

router = APIRouter(prefix="/api/templates")

# Demo templates - in production, these would come from a database
DEMO_TEMPLATES = [
    {
        "id": "3d_generator",
        "name": "3D Generator",
        "description": "Your friendly 3D asset generator. Simply describe an object, and we'll craft a unique 3D icon for you in our signature red and silver style. Optionally upload up to 3 reference images.",
        "category": "3D Generation",
        "thumbnail": "/api/file/3d_icon.png",
        "model": "gemini-2.5-flash-image-preview",
        "provider": "gemini",
        "is_public": True,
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
    {
        "id": "marketing_campaign",
        "name": "Marketing Campaign",
        "description": "Create stunning marketing visuals with AI. Perfect for social media, ads, and promotional content. Generate multiple variations quickly.",
        "category": "Marketing",
        "thumbnail": "/api/file/campaign-banner.png",
        "model": "freepik-seedream-v4",
        "provider": "freepik",
        "is_public": True,
        "workflow": {
            "model": "freepik-seedream-v4",
            "provider": "freepik",
            "prompt_template": "Professional marketing visual for {prompt}, modern and eye-catching, high quality, commercial photography style",
            "negative_prompt": "low quality, blurry, unprofessional",
            "prompt_placeholder": "Describe your campaign (e.g., 'summer sale fashion brand', 'tech product launch')",
            "supports_input_images": False,
            "max_input_images": 0,
        },
    },
    {
        "id": "product_mockup",
        "name": "Product Mockup",
        "description": "Generate realistic product mockups and lifestyle shots. Perfect for e-commerce, presentations, and portfolios.",
        "category": "Product Design",
        "thumbnail": "/api/file/mockup-1.png",
        "model": "freepik-seedream-v4",
        "provider": "freepik",
        "is_public": True,
        "workflow": {
            "model": "freepik-seedream-v4",
            "provider": "freepik",
            "prompt_template": "Professional product mockup of {prompt}, clean minimalist background, studio lighting, photorealistic",
            "negative_prompt": "messy, cluttered, low quality",
            "prompt_placeholder": "Describe your product (e.g., 'smartphone on desk', 'coffee mug branding')",
            "supports_input_images": True,
            "max_input_images": 2,
        },
    },
    {
        "id": "social_media_post",
        "name": "Social Media Post",
        "description": "Create engaging social media content optimized for Instagram, Facebook, Twitter, and LinkedIn. Multiple aspect ratios supported.",
        "category": "Social Media",
        "thumbnail": "/api/file/design-element.png",
        "model": "freepik-seedream-v4",
        "provider": "freepik",
        "is_public": True,
        "workflow": {
            "model": "freepik-seedream-v4",
            "provider": "freepik",
            "prompt_template": "Eye-catching social media post for {prompt}, vibrant colors, modern design, professional quality",
            "negative_prompt": "boring, dull, low quality",
            "prompt_placeholder": "Describe your post (e.g., 'motivational quote', 'product announcement')",
            "supports_input_images": True,
            "max_input_images": 1,
        },
    },
    {
        "id": "illustration_art",
        "name": "Illustration & Art",
        "description": "Create beautiful illustrations and artistic visuals. Perfect for storytelling, children's books, and creative projects.",
        "category": "Art & Design",
        "thumbnail": "/api/file/creative-forge-logo.png",
        "model": "gemini-2.5-flash-image-preview",
        "provider": "gemini",
        "is_public": True,
        "workflow": {
            "model": "gemini-2.5-flash-image-preview",
            "provider": "gemini",
            "prompt_template": "Beautiful illustration of {prompt}, artistic style, vibrant colors, detailed and expressive",
            "negative_prompt": "blurry, low quality, amateur",
            "prompt_placeholder": "Describe your illustration (e.g., 'children playing in park', 'fantasy landscape')",
            "supports_input_images": True,
            "max_input_images": 3,
        },
    },
    {
        "id": "banner_design",
        "name": "Banner & Header",
        "description": "Design professional banners and headers for websites, social media covers, and digital displays. Wide format optimized.",
        "category": "Web Design",
        "thumbnail": "/api/file/campaign-cover.png",
        "model": "freepik-seedream-v4",
        "provider": "freepik",
        "is_public": True,
        "workflow": {
            "model": "freepik-seedream-v4",
            "provider": "freepik",
            "prompt_template": "Professional web banner design for {prompt}, modern layout, bold typography, high impact visual",
            "negative_prompt": "cluttered, unprofessional, low quality",
            "prompt_placeholder": "Describe your banner (e.g., 'tech conference', 'online course header')",
            "supports_input_images": False,
            "max_input_images": 0,
        },
    },
]


class GenerateTemplateAssetRequest(BaseModel):
    prompt: str


@router.get("/list_templates")
async def list_templates():
    """Get all available templates (both predefined and user-created)"""
    from services.db_service import db_service
    from services.storage_service import supabase_storage_service
    
    # Get user-created templates with error handling
    user_templates = []
    try:
        user_templates = await db_service.get_user_templates()
    except Exception as e:
        print(f"⚠️  Error fetching user templates: {e}")
        import traceback
        traceback.print_exc()
    
    # Combine predefined templates with user templates
    all_templates = DEMO_TEMPLATES + user_templates
    
    # 🎯 FIX: Use first gallery image as thumbnail if no thumbnail exists
    for template in all_templates:
        if not template.get('thumbnail'):
            try:
                # Get first asset from gallery
                assets = await db_service.get_template_assets(template['id'], limit=1, offset=0)
                if assets and len(assets) > 0:
                    first_asset = assets[0]
                    filename = first_asset.get('file_path', '')
                    if filename:
                        # Try Supabase Storage URL first
                        try:
                            thumbnail_url = await supabase_storage_service.get_public_url(filename, directory='canvases')
                        except:
                            # Fallback to local URL
                            thumbnail_url = f'/api/file/{filename}'
                        
                        template['thumbnail'] = thumbnail_url
                        print(f"📸 Auto-set thumbnail for '{template['name']}': {thumbnail_url[:60]}...")
            except Exception as e:
                print(f"⚠️  Could not load thumbnail for template '{template.get('name')}': {e}")
    
    return all_templates


@router.get("/{template_id}")
async def get_template(template_id: str):
    """Get a specific template by ID"""
    from services.db_service import db_service
    
    # Check predefined templates first
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    
    # If not found in predefined, check user templates
    if not template and template_id.startswith('user_'):
        try:
            user_templates = await db_service.get_user_templates()
            template = next((t for t in user_templates if t["id"] == template_id), None)
        except Exception as e:
            print(f"⚠️  Error fetching user template: {e}")
            import traceback
            traceback.print_exc()
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    return template


@router.post("/{template_id}/apply")
async def apply_template(template_id: str, request: Request):
    """Apply a template to format a prompt"""
    from services.db_service import db_service
    
    # Check predefined templates first
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    
    # If not found in predefined, check user templates
    if not template and template_id.startswith('user_'):
        try:
            user_templates = await db_service.get_user_templates()
            template = next((t for t in user_templates if t["id"] == template_id), None)
        except Exception as e:
            print(f"⚠️  Error fetching user template: {e}")
    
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
    
    # Get template (check both predefined and user templates)
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    
    # If not found in predefined, check user templates
    if not template and template_id.startswith('user_'):
        try:
            user_templates = await db_service.get_user_templates()
            template = next((t for t in user_templates if t["id"] == template_id), None)
        except Exception as e:
            print(f"⚠️  Error fetching user template: {e}")
    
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
        
        # 🎯 Get proper URL (Supabase Storage if available)
        from services.storage_service import supabase_storage_service
        try:
            image_url = await supabase_storage_service.get_public_url(filename, directory='canvases')
            storage_url = image_url
        except:
            # Fallback to local URL
            image_url = f"/api/file/{filename}"
            storage_url = None
        
        return {
            "status": "success",
            "template_id": template_id,
            "template_name": template["name"],
            "original_prompt": user_prompt,
            "final_prompt": final_prompt,
            "asset_id": asset_id,
            "filename": filename,
            "url": image_url,  # Use proper URL (Supabase or local)
            "storage_url": storage_url,  # Supabase URL if available
            "local_url": f"/api/file/{filename}",  # Local fallback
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
    from services.storage_service import supabase_storage_service
    
    # Check predefined templates first
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    
    # If not found in predefined, check user templates
    if not template and template_id.startswith('user_'):
        try:
            user_templates = await db_service.get_user_templates()
            template = next((t for t in user_templates if t["id"] == template_id), None)
        except Exception as e:
            print(f"⚠️  Error fetching user template: {e}")
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Get assets from database
    assets = await db_service.get_template_assets(template_id, limit, offset)
    total_count = await db_service.get_template_asset_count(template_id)
    
    # 🎯 FIX: Convert file_path to proper URLs (Supabase Storage if available)
    for asset in assets:
        filename = asset.get('file_path', '')
        if filename:
            # Try to construct Supabase Storage URL first
            try:
                supabase_url = await supabase_storage_service.get_public_url(filename, directory='canvases')
                asset['url'] = supabase_url
                asset['storage_url'] = supabase_url
            except:
                # Fallback to local /api/file/ endpoint
                asset['url'] = f'/api/file/{filename}'
                asset['storage_url'] = None
            
            asset['local_url'] = f'/api/file/{filename}'
        else:
            asset['url'] = None
            asset['storage_url'] = None
            asset['local_url'] = None
    
    return {
        "template_id": template_id,
        "template_name": template["name"],
        "total_count": total_count,
        "assets": assets,
        "limit": limit,
        "offset": offset,
    }


class CreateUserTemplateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    cover_image: str  # base64 data URL
    canvas_id: str
    session_id: str
    messages: List[Dict[str, Any]]
    canvas_data: Dict[str, Any]


@router.post("/create_user_template")
async def create_user_template(request_data: CreateUserTemplateRequest):
    """Create a new user template from a canvas"""
    from services.db_service import db_service
    from services.file_service import file_service
    import base64
    import os
    from services.config_service import FILES_DIR
    
    try:
        # Generate template ID
        template_id = f"user_{nanoid_generate()}"
        
        # Save cover image
        cover_image_data = request_data.cover_image
        if cover_image_data.startswith('data:image'):
            # Extract base64 data
            base64_data = cover_image_data.split(',')[1]
            image_data = base64.b64decode(base64_data)
            
            # Save to file
            cover_filename = f"{template_id}_cover.png"
            cover_path = os.path.join(FILES_DIR, cover_filename)
            with open(cover_path, 'wb') as f:
                f.write(image_data)
            
            thumbnail_url = f"/api/serve_file?file_path={cover_filename}"
        else:
            thumbnail_url = cover_image_data
        
        # Save template to database
        await db_service.create_user_template(
            template_id=template_id,
            name=request_data.name,
            description=request_data.description,
            thumbnail=thumbnail_url,
            canvas_id=request_data.canvas_id,
            session_id=request_data.session_id,
            messages=json.dumps(request_data.messages),
            canvas_data=json.dumps(request_data.canvas_data),
        )
        
        return {
            "status": "success",
            "template_id": template_id,
            "message": "Template created successfully"
        }
    except Exception as e:
        print(f"❌ Error creating user template: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to create template: {str(e)}")


class CreateTemplateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    category: Optional[str] = "Custom"
    model: str
    provider: str
    thumbnail: Optional[str] = None
    workflow: Dict[str, Any]
    is_public: bool = True
    tags: Optional[List[str]] = []


@router.post("/create")
async def create_template(request_data: CreateTemplateRequest):
    """Create a new template"""
    from services.db_service import db_service
    from services.config_service import FILES_DIR
    import os
    import base64
    
    try:
        # Generate template ID
        template_id = f"user_{nanoid_generate()}"
        
        # Save thumbnail if provided
        thumbnail_url = None
        if request_data.thumbnail:
            if request_data.thumbnail.startswith('data:image'):
                # Extract base64 data
                base64_data = request_data.thumbnail.split(',')[1]
                image_data = base64.b64decode(base64_data)
                
                # Save to file
                thumbnail_filename = f"{template_id}_thumbnail.png"
                thumbnail_path = os.path.join(FILES_DIR, thumbnail_filename)
                os.makedirs(os.path.dirname(thumbnail_path), exist_ok=True)
                with open(thumbnail_path, 'wb') as f:
                    f.write(image_data)
                
                thumbnail_url = f"/api/serve_file?file_path={thumbnail_filename}"
            else:
                thumbnail_url = request_data.thumbnail
        
        # Create template object
        template_data = {
            "id": template_id,
            "name": request_data.name,
            "description": request_data.description or "",
            "category": request_data.category or "Custom",
            "model": request_data.model,
            "provider": request_data.provider,
            "thumbnail": thumbnail_url,
            "workflow": request_data.workflow,
            "is_public": request_data.is_public,
            "tags": request_data.tags or [],
        }
        
        # Save to database (we'll use create_user_template method)
        await db_service.create_user_template(
            template_id=template_id,
            name=request_data.name,
            description=request_data.description,
            thumbnail=thumbnail_url,
            canvas_id=None,
            session_id=None,
            messages=json.dumps([]),
            canvas_data=json.dumps(template_data),
        )
        
        return {
            "status": "success",
            "template_id": template_id,
            "template": template_data,
            "message": "Template created successfully"
        }
    except Exception as e:
        print(f"❌ Error creating template: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to create template: {str(e)}")


@router.delete("/{template_id}")
async def delete_user_template(template_id: str):
    """Delete a user template"""
    from services.db_service import db_service
    
    # Only allow deleting user templates (not predefined ones)
    if not template_id.startswith("user_"):
        raise HTTPException(status_code=403, detail="Cannot delete predefined templates")
    
    try:
        await db_service.delete_user_template(template_id)
        return {
            "status": "success",
            "message": "Template deleted successfully"
        }
    except Exception as e:
        print(f"❌ Error deleting user template: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete template: {str(e)}")
