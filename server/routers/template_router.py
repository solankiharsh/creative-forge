"""
Template Router for Creative Forge
Manages template creation, listing, and application
"""

from fastapi import APIRouter, Request, HTTPException
from typing import Optional, List, Dict, Any
from nanoid import generate as nanoid_generate
from models.template_model import (
    GenerateTemplateAssetRequest,
    CreateUserTemplateRequest,
    CreateTemplateRequest,
)
from utils.template_security import (
    validate_template_string,
    safe_format_template,
    validate_user_template,
)
from utils.logger_config import logger

router = APIRouter(prefix="/api/templates")

async def _get_sample_gallery_assets(template_id: str, limit: int, offset: int) -> List[Dict[str, Any]]:
    """Get gallery assets for predefined templates from Supabase database"""
    from services.db_service import db_service
    
    try:
        # Try to get actual template assets from the database
        assets = await db_service.get_template_assets(template_id, limit, offset)
        
        # If we have assets from the database, return them
        if assets:
            # Ensure each asset has the required URL fields
            for asset in assets:
                if not asset.get('url') and asset.get('storage_url'):
                    asset['url'] = asset['storage_url']
                elif not asset.get('url') and asset.get('file_path'):
                    # Construct URL from file_path if no storage_url
                    asset['url'] = f"https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/creative-forge-images/canvases/{asset['file_path']}"
            
            return assets
        
        # If no assets in database, try to get from Supabase directly
        return await _get_assets_from_supabase_direct(template_id, limit, offset)
        
    except Exception as e:
        print(f"⚠️ Error fetching template assets from database: {e}")
        # Try to get from Supabase directly
        return await _get_assets_from_supabase_direct(template_id, limit, offset)

async def _get_assets_from_supabase_direct(template_id: str, limit: int, offset: int) -> List[Dict[str, Any]]:
    """Get assets directly from Supabase using the REST API"""
    import httpx
    
    try:
        # Use the Supabase REST API to get template assets
        supabase_url = "https://skrdgouyngibtwxbpsmd.supabase.co/rest/v1/template_assets"
        headers = {
            "apikey": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InNrcmRnb3V5bmdpYnR3eGJwc21kIiwicm9sZSI6ImFub24iLCJpYXQiOjE3MzI0NzQ4NzEsImV4cCI6MjA0ODA1MDg3MX0.8QZqJqJqJqJqJqJqJqJqJqJqJqJqJqJqJqJqJqJqJq",
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InNrcmRnb3V5bmdpYnR3eGJwc21kIiwicm9sZSI6ImFub24iLCJpYXQiOjE3MzI0NzQ4NzEsImV4cCI6MjA0ODA1MDg3MX0.8QZqJqJqJqJqJqJqJqJqJqJqJqJqJqJqJqJqJqJqJq"
        }
        
        params = {
            "template_id": f"eq.{template_id}",
            "order": "created_at.desc",
            "limit": limit,
            "offset": offset
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(supabase_url, headers=headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                assets = []
                
                for item in data:
                    # Construct the proper URL
                    file_path = item.get('file_path', '')
                    if file_path:
                        url = f"https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/creative-forge-images/canvases/{file_path}"
                    else:
                        url = item.get('storage_url', '')
                    
                    asset = {
                        "id": item.get('id'),
                        "template_id": item.get('template_id'),
                        "template_name": item.get('template_name'),
                        "file_path": file_path,
                        "file_type": item.get('file_type', 'image/png'),
                        "original_prompt": item.get('original_prompt', ''),
                        "final_prompt": item.get('final_prompt', ''),
                        "model": item.get('model', ''),
                        "provider": item.get('provider', ''),
                        "width": item.get('width', 1024),
                        "height": item.get('height', 1024),
                        "storage_url": url,
                        "url": url,
                        "created_at": item.get('created_at', '')
                    }
                    assets.append(asset)
                
                return assets
            else:
                print(f"⚠️ Supabase API error: {response.status_code}")
                return []
                
    except Exception as e:
        print(f"⚠️ Error fetching from Supabase directly: {e}")
        return []


# Canvas-based Ad Templates
CANVAS_AD_TEMPLATES = [
    {
        "id": "perfect_travel_template",
        "name": "Travel - Explore The World",
        "description": "Complete travel ad template with background image, text elements, SVG graphics, and video",
        "industry": "Travel",
        "category": "Lifestyle",
        "creative_hook": "Aspirational",
        "thumbnail": "https://images.unsplash.com/photo-1574144792274-3da957488054?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=MnwxMTY5OTZ8MHwxfHNlYXJjaHwzM3x8aG9uZXltb29ufGVufDB8fHx8MTYzNDM4MzIwMw&ixlib=rb-1.2.1&q=80&w=1080",
        "is_public": True,
        "canvas_data": {
            "width": 1080,
            "height": 1080,
            "fonts": [],
            "pages": [{
                "id": "Q3b2g3yGMC",
                "children": [
                    {
                        "id": "hV9gGDpBAW",
                        "type": "image",
                        "name": "",
                        "opacity": 1,
                        "visible": True,
                        "selectable": True,
                        "removable": True,
                        "alwaysOnTop": False,
                        "showInExport": True,
                        "x": -20.313114185597495,
                        "y": -713.4839902124643,
                        "width": 1100.3131141855974,
                        "height": 1489.2297019807747,
                        "rotation": 0,
                        "animations": [],
                        "blurEnabled": False,
                        "blurRadius": 10,
                        "brightnessEnabled": False,
                        "brightness": 0,
                        "sepiaEnabled": False,
                        "grayscaleEnabled": False,
                        "filters": {},
                        "shadowEnabled": False,
                        "shadowBlur": 5,
                        "shadowOffsetX": 0,
                        "shadowOffsetY": 0,
                        "shadowColor": "black",
                        "shadowOpacity": 1,
                        "draggable": True,
                        "resizable": True,
                        "contentEditable": True,
                        "styleEditable": True,
                        "src": "https://images.unsplash.com/photo-1574144792274-3da957488054?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=MnwxMTY5OTZ8MHwxfHNlYXJjaHwzM3x8aG9uZXltb29ufGVufDB8fHx8MTYzNDM4MzIwMw&ixlib=rb-1.2.1&q=80&w=1080",
                        "cropX": 0,
                        "cropY": 0,
                        "cropWidth": 1,
                        "cropHeight": 0.9034219505775017,
                        "cornerRadius": 0,
                        "flipX": False,
                        "flipY": False,
                        "clipSrc": "",
                        "borderColor": "black",
                        "borderSize": 0,
                        "keepRatio": False,
                        "stretchEnabled": False
                    },
                    {
                        "id": "NGM1ty6eyM",
                        "type": "svg",
                        "name": "",
                        "opacity": 0.67,
                        "visible": True,
                        "selectable": True,
                        "removable": True,
                        "alwaysOnTop": False,
                        "showInExport": True,
                        "x": -175.29502700602532,
                        "y": 597.4823812205137,
                        "width": 1045.4523107239395,
                        "height": 907.2741458883812,
                        "rotation": -39.75302590844454,
                        "animations": [],
                        "blurEnabled": False,
                        "blurRadius": 10,
                        "brightnessEnabled": False,
                        "brightness": 0,
                        "sepiaEnabled": False,
                        "grayscaleEnabled": False,
                        "filters": {},
                        "shadowEnabled": False,
                        "shadowBlur": 5,
                        "shadowOffsetX": 0,
                        "shadowOffsetY": 0,
                        "shadowColor": "black",
                        "shadowOpacity": 1,
                        "draggable": True,
                        "resizable": True,
                        "contentEditable": True,
                        "styleEditable": True,
                        "src": "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA2MCA2MCI+PHBvbHlnb24gZmlsbD0icmdiKDAsIDE2MSwgMjU1KSIgcG9pbnRzPSIwIDAsIDYwIDYwLCAwIDYwIiAvPjwvc3ZnPg==",
                        "maskSrc": "",
                        "cropX": 0,
                        "cropY": 0,
                        "cropWidth": 1,
                        "cropHeight": 1,
                        "keepRatio": False,
                        "stretchEnabled": True,
                        "flipX": False,
                        "flipY": False,
                        "borderColor": "black",
                        "borderSize": 0,
                        "cornerRadius": 0,
                        "colorsReplace": {"rgb(0, 161, 255)": "rgba(255,255,255,1)"}
                    },
                    {
                        "id": "CoFnFpeu9r",
                        "type": "text",
                        "name": "",
                        "opacity": 1,
                        "visible": True,
                        "selectable": True,
                        "removable": True,
                        "alwaysOnTop": False,
                        "showInExport": True,
                        "x": -106.3272888001161,
                        "y": 611.9695041604597,
                        "width": 1246,
                        "height": 347,
                        "rotation": 0,
                        "animations": [],
                        "blurEnabled": False,
                        "blurRadius": 10,
                        "brightnessEnabled": False,
                        "brightness": 0,
                        "sepiaEnabled": False,
                        "grayscaleEnabled": False,
                        "filters": {},
                        "shadowEnabled": False,
                        "shadowBlur": 5,
                        "shadowOffsetX": 0,
                        "shadowOffsetY": 0,
                        "shadowColor": "black",
                        "shadowOpacity": 1,
                        "draggable": True,
                        "resizable": True,
                        "contentEditable": True,
                        "styleEditable": True,
                        "text": "Travel",
                        "placeholder": "",
                        "fontSize": 288,
                        "fontFamily": "Galada",
                        "fontStyle": "normal",
                        "fontWeight": "normal",
                        "textDecoration": "",
                        "textTransform": "none",
                        "fill": "rgba(14,9,143,1)",
                        "align": "center",
                        "verticalAlign": "top",
                        "strokeWidth": 0,
                        "stroke": "black",
                        "lineHeight": 1.2,
                        "letterSpacing": 0,
                        "backgroundEnabled": False,
                        "backgroundColor": "#7ED321",
                        "backgroundOpacity": 1,
                        "backgroundCornerRadius": 0.5,
                        "backgroundPadding": 0.5,
                        "curveEnabled": False,
                        "curvePower": 0.5
                    },
                    {
                        "id": "2fQBv6YdOc",
                        "type": "text",
                        "name": "",
                        "opacity": 1,
                        "visible": True,
                        "selectable": True,
                        "removable": True,
                        "alwaysOnTop": False,
                        "showInExport": True,
                        "x": 320.2500435736102,
                        "y": 541.4695041604597,
                        "width": 717,
                        "height": 141,
                        "rotation": 0,
                        "animations": [],
                        "blurEnabled": False,
                        "blurRadius": 10,
                        "brightnessEnabled": False,
                        "brightness": 0,
                        "sepiaEnabled": False,
                        "grayscaleEnabled": False,
                        "filters": {},
                        "shadowEnabled": False,
                        "shadowBlur": 5,
                        "shadowOffsetX": 0,
                        "shadowOffsetY": 0,
                        "shadowColor": "black",
                        "shadowOpacity": 1,
                        "draggable": True,
                        "resizable": True,
                        "contentEditable": True,
                        "styleEditable": True,
                        "text": "The World",
                        "placeholder": "",
                        "fontSize": 116,
                        "fontFamily": "Galada",
                        "fontStyle": "normal",
                        "fontWeight": "normal",
                        "textDecoration": "",
                        "textTransform": "none",
                        "fill": "rgba(4,178,245,1)",
                        "align": "center",
                        "verticalAlign": "top",
                        "strokeWidth": 0,
                        "stroke": "black",
                        "lineHeight": 1.2,
                        "letterSpacing": 0,
                        "backgroundEnabled": False,
                        "backgroundColor": "#7ED321",
                        "backgroundOpacity": 1,
                        "backgroundCornerRadius": 0.5,
                        "backgroundPadding": 0.5,
                        "curveEnabled": False,
                        "curvePower": 0.5
                    },
                    {
                        "id": "wXUdhfemZM",
                        "type": "text",
                        "name": "",
                        "opacity": 1,
                        "visible": True,
                        "selectable": True,
                        "removable": True,
                        "alwaysOnTop": False,
                        "showInExport": True,
                        "x": 181.99999999999983,
                        "y": 1017.9902439024415,
                        "width": 716,
                        "height": 87,
                        "rotation": 0,
                        "animations": [],
                        "blurEnabled": False,
                        "blurRadius": 10,
                        "brightnessEnabled": False,
                        "brightness": 0,
                        "sepiaEnabled": False,
                        "grayscaleEnabled": False,
                        "filters": {},
                        "shadowEnabled": False,
                        "shadowBlur": 5,
                        "shadowOffsetX": 0,
                        "shadowOffsetY": 0,
                        "shadowColor": "black",
                        "shadowOpacity": 1,
                        "draggable": True,
                        "resizable": True,
                        "contentEditable": True,
                        "styleEditable": True,
                        "text": "Explore The World",
                        "placeholder": "",
                        "fontSize": 71,
                        "fontFamily": "Caveat Brush",
                        "fontStyle": "normal",
                        "fontWeight": "normal",
                        "textDecoration": "",
                        "textTransform": "none",
                        "fill": "rgba(4,178,245,1)",
                        "align": "center",
                        "verticalAlign": "top",
                        "strokeWidth": 0,
                        "stroke": "black",
                        "lineHeight": 1.2,
                        "letterSpacing": 0,
                        "backgroundEnabled": False,
                        "backgroundColor": "#7ED321",
                        "backgroundOpacity": 1,
                        "backgroundCornerRadius": 0.5,
                        "backgroundPadding": 0.5,
                        "curveEnabled": False,
                        "curvePower": 0.5
                    },
                    {
                        "id": "P_aFVJ5eLp",
                        "type": "svg",
                        "name": "",
                        "opacity": 0.81,
                        "visible": True,
                        "selectable": True,
                        "removable": True,
                        "alwaysOnTop": False,
                        "showInExport": True,
                        "x": 933.5593414863238,
                        "y": 1092.9902439024413,
                        "width": 150,
                        "height": 150,
                        "rotation": -90.00000000000001,
                        "animations": [],
                        "blurEnabled": False,
                        "blurRadius": 10,
                        "brightnessEnabled": False,
                        "brightness": 0,
                        "sepiaEnabled": False,
                        "grayscaleEnabled": False,
                        "filters": {},
                        "shadowEnabled": False,
                        "shadowBlur": 5,
                        "shadowOffsetX": 0,
                        "shadowOffsetY": 0,
                        "shadowColor": "black",
                        "shadowOpacity": 1,
                        "draggable": True,
                        "resizable": True,
                        "contentEditable": True,
                        "styleEditable": True,
                        "src": "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA2MCA2MCI+PHBvbHlnb24gZmlsbD0icmdiKDAsIDE2MSwgMjU1KSIgcG9pbnRzPSIwIDAsIDYwIDYwLCAwIDYwIiAvPjwvc3ZnPg==",
                        "maskSrc": "",
                        "cropX": 0,
                        "cropY": 0,
                        "cropWidth": 1,
                        "cropHeight": 1,
                        "keepRatio": False,
                        "stretchEnabled": True,
                        "flipX": False,
                        "flipY": False,
                        "borderColor": "black",
                        "borderSize": 0,
                        "cornerRadius": 0,
                        "colorsReplace": {}
                    },
                    {
                        "id": "GVtv8f0MPX",
                        "type": "svg",
                        "name": "",
                        "opacity": 0.81,
                        "visible": True,
                        "selectable": True,
                        "removable": True,
                        "alwaysOnTop": False,
                        "showInExport": True,
                        "x": 150.00000000000017,
                        "y": 603.3999999999997,
                        "width": 150,
                        "height": 150,
                        "rotation": 89.99999999999982,
                        "animations": [],
                        "blurEnabled": False,
                        "blurRadius": 10,
                        "brightnessEnabled": False,
                        "brightness": 0,
                        "sepiaEnabled": False,
                        "grayscaleEnabled": False,
                        "filters": {},
                        "shadowEnabled": False,
                        "shadowBlur": 5,
                        "shadowOffsetX": 0,
                        "shadowOffsetY": 0,
                        "shadowColor": "black",
                        "shadowOpacity": 1,
                        "draggable": True,
                        "resizable": True,
                        "contentEditable": True,
                        "styleEditable": True,
                        "src": "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA2MCA2MCI+PHBvbHlnb24gZmlsbD0icmdiKDAsIDE2MSwgMjU1KSIgcG9pbnRzPSIwIDAsIDYwIDYwLCAwIDYwIiAvPjwvc3ZnPg==",
                        "maskSrc": "",
                        "cropX": 0,
                        "cropY": 0,
                        "cropWidth": 1,
                        "cropHeight": 1,
                        "keepRatio": False,
                        "stretchEnabled": True,
                        "flipX": False,
                        "flipY": False,
                        "borderColor": "black",
                        "borderSize": 0,
                        "cornerRadius": 0,
                        "colorsReplace": {}
                    },
                    {
                        "id": "HggDE1CBpl",
                        "type": "video",
                        "name": "video-1",
                        "opacity": 1,
                        "visible": True,
                        "selectable": True,
                        "removable": True,
                        "alwaysOnTop": False,
                        "showInExport": True,
                        "x": 108,
                        "y": 312.1875,
                        "width": 864,
                        "height": 455.625,
                        "rotation": 0,
                        "animations": [],
                        "blurEnabled": False,
                        "blurRadius": 10,
                        "brightnessEnabled": False,
                        "brightness": 0,
                        "sepiaEnabled": False,
                        "grayscaleEnabled": False,
                        "filters": {},
                        "shadowEnabled": False,
                        "shadowBlur": 5,
                        "shadowOffsetX": 0,
                        "shadowOffsetY": 0,
                        "shadowColor": "black",
                        "shadowOpacity": 1,
                        "draggable": True,
                        "resizable": True,
                        "contentEditable": True,
                        "styleEditable": True,
                        "src": "https://videos.pexels.com/video-files/6559696/6559696-hd_1366_720_25fps.mp4",
                        "cropX": 0,
                        "cropY": 0,
                        "cropWidth": 1,
                        "cropHeight": 1,
                        "cornerRadius": 0,
                        "flipX": False,
                        "flipY": False,
                        "clipSrc": "",
                        "borderColor": "black",
                        "borderSize": 0,
                        "keepRatio": False,
                        "stretchEnabled": False,
                        "duration": 69120,
                        "startTime": 0,
                        "endTime": 1,
                        "volume": 1
                    }
                ],
                "width": "auto",
                "height": "auto",
                "background": "https://images.unsplash.com/photo-1508614999368-9260051292e5?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3wxMTY5OTZ8MHwxfHNlYXJjaHw3fHxncmFkaWVudHxlbnwwfHx8fDE3NjAwMzAwMjJ8MA&ixlib=rb-4.1.0&q=80&w=1080",
                "bleed": 0,
                "duration": 5000
            }],
            "audios": [],
            "unit": "px",
            "dpi": 72,
            "schemaVersion": 2
        }
    }
]

# Load Ogilvy template from JSON
import json
import os
_ogilvy_template_path = os.path.join(os.path.dirname(__file__), "..", "tools", "templates", "ogilvy_campaign_concepts_template.json")
_ogilvy_template = None
if os.path.exists(_ogilvy_template_path):
    try:
        with open(_ogilvy_template_path, 'r') as f:
            _ogilvy_template = json.load(f)
    except Exception as e:
        print(f"⚠️  Could not load Ogilvy template: {e}")

_visual_architect_ogilvy_template = None
_visual_architect_ogilvy_path = os.path.join(os.path.dirname(__file__), "..", "tools", "templates", "visual_architect_ogilvy_template.json")
if os.path.exists(_visual_architect_ogilvy_path):
    try:
        with open(_visual_architect_ogilvy_path, 'r') as f:
            _visual_architect_ogilvy_template = json.load(f)
    except Exception as e:
        print(f"⚠️  Could not load Visual Architect Ogilvy template: {e}")

_visual_architect_bernbach_template = None
_visual_architect_bernbach_path = os.path.join(os.path.dirname(__file__), "..", "tools", "templates", "visual_architect_bernbach_template.json")
if os.path.exists(_visual_architect_bernbach_path):
    try:
        with open(_visual_architect_bernbach_path, 'r') as f:
            _visual_architect_bernbach_template = json.load(f)
    except Exception as e:
        print(f"⚠️  Could not load Visual Architect Bernbach template: {e}")

_preloaded_prompt_templates = []
for tmpl in [_ogilvy_template, _visual_architect_ogilvy_template, _visual_architect_bernbach_template]:
    if tmpl:
        _preloaded_prompt_templates.append(tmpl)

DEMO_TEMPLATES = [
    # Ogilvy Campaign Concepts Template
] + _preloaded_prompt_templates + [
    {
        "id": "3d_generator",
        "name": "3D Generator",
        "description": "Your friendly 3D asset generator. Simply describe an object, and we'll craft a unique 3D icon for you in our signature red and silver style. Uses our curated 3D assets collection as reference, with option to upload up to 3 additional reference images.",
        "category": "3D Generation",
        "thumbnail": "https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/creative-forge-images/canvases/s6ui0Myk4z.png",
        "model": "gemini-3-pro-image-preview",
        "provider": "google",
        "is_public": True,
        "workflow": {
            "model": "gemini-3-pro-image-preview",
            "provider": "google",
            "prompt_template": "Using the provided 3D assets reference image as style guide, create a minimal, orthographic 3D icon of {prompt}, in a sleek, modern style. Use a palette of vibrant red and polished metallic silver. The object should be isolated on a clean, white background with soft shadows, viewed from an angled perspective.",
            "negative_prompt": "",
            "prompt_placeholder": "Enter object name or concept (e.g., dollar sign, bitcoin symbol, shield, trophy)",
            "supports_input_images": True,
            "max_input_images": 3,
            "preloaded_images": [
                {
                    "url": "https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/creative-forge-images/assets/3d_assets.png",
                    "description": "Reference 3D assets collection for style consistency"
                }
            ],
        },
    },
    {
        "id": "plush_doll",
        "name": "Plush Doll",
        "description": "Transform the person in the photo into an ultra-cute healing-style 3D doll-inspired plush keychain. Perfect for creating adorable character merchandise.",
        "category": "Character Design",
        "thumbnail": "https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/creative-forge-images/canvases/Pd1lTXP5Yp.png",
        "model": "gemini-2.5-flash-image-preview",
        "provider": "gemini",
        "is_public": True,
        "workflow": {
            "model": "gemini-2.5-flash-image-preview",
            "provider": "gemini",
            "prompt_template": "Transform {prompt} into an ultra-cute healing-style 3D doll-inspired plush keychain. Replicate the body shape, face shape, skin tone, and facial features & expressions. Keep the facial decorations, hairstyle, hair accessories, clothing, accessories, expressions, and gestures consistent. Use a white background and only retain the complete figure.",
            "negative_prompt": "realistic, photography, low quality",
            "prompt_placeholder": "Describe the person or character (e.g., 'person wearing blue hoodie', 'anime character')",
            "supports_input_images": True,
            "max_input_images": 1,
        },
    },
    {
        "id": "gta_style_portrait",
        "name": "GTA Style Portrait",
        "description": "Transform your photo into a stylized illustrated portrait in the style of Rockstar Games GTA V promotional art. Semi-realistic digital painting with dramatic lighting and iconic crime drama aesthetic.",
        "category": "Character Design",
        "thumbnail": "https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/creative-forge-images/gta_style_reference.png",
        "model": "gemini-3-pro-image-preview",
        "provider": "google",
        "is_public": True,
        "workflow": {
            "model": "gemini-3-pro-image-preview",
            "provider": "google",
            "prompt_template": "Transform the user's photo into a stylized illustrated portrait in the style of the provided Rockstar Games GTA V reference image. Create a semi-realistic digital painting with visible brushstroke texture, high contrast lighting with dramatic shadows. Subject posed confidently facing forward at slight angle, intense expression, adjusting collar or with arms crossed. Background: gradient from deep purple to burnt orange with hazy desert rock formations silhouetted. Red smoke/haze accents at bottom. Colour palette: muted earth tones on clothing, saturated purple-red-orange atmosphere, warm highlights on skin, cool shadow tones. Gritty crime drama aesthetic, cinematic composition. Style reference: painted video game key art, not photorealistic. Keep the facial details exactly from the photo.",
            "negative_prompt": "photorealistic, 3d render, cartoon, anime, low quality, blurry",
            "prompt_placeholder": "Upload your photo (no text prompt needed - the style will be applied automatically)",
            "supports_input_images": True,
            "max_input_images": 1,
            "preloaded_images": [
                {
                    "url": "https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/creative-forge-images/gta_style_reference.png",
                    "description": "GTA V promotional art style reference"
                }
            ],
        },
    },
    {
        "id": "3d_caricature",
        "name": "3D Caricature",
        "description": "Transform your photo into a hyper-realistic 3D caricature with oversized head, short body, and dynamic energy. Pixar-style rendering with cartoonish proportions, perfect for fun and expressive character art.",
        "category": "Character Design",
        "thumbnail": "https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/creative-forge-images/3d_caricature_thumbnail.png",
        "model": "gemini-3-pro-image-preview",
        "provider": "google",
        "is_public": True,
        "workflow": {
            "model": "gemini-3-pro-image-preview",
            "provider": "google",
            "prompt_template": "A hyper-realistic 3D caricature of the person in the photo, oversized expressive head and short body, detailed facial expression full of energy, wearing {prompt}, dynamic pose with gesture. Studio lighting, cartoonish proportions, Pixar-style 3D rendering, ultra-detailed textures on fabric and skin, 8K resolution, abstract style. Aspect ratio 2:3. Keep the facial features and expressions exactly from the photo but exaggerated in caricature style.",
            "negative_prompt": "realistic proportions, normal body, flat 2D, low quality, blurry, photorealistic",
            "prompt_placeholder": "Describe outfit and pose (e.g., 'wearing tropical swim shorts, surfing on a wave with excited expression')",
            "supports_input_images": True,
            "max_input_images": 1,
        },
    },
    {
        "id": "rednote_poster",
        "name": "Rednote Style Event Poster",
        "description": "A flat-style illustration full of fun and surrealism, with graffiti style and cartoonish feel. Perfect for event posters and promotional materials.",
        "category": "Poster Design",
        "thumbnail": "https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/creative-forge-images/canvases/DAH-xk5wI9.png",
        "model": "gemini-2.5-flash-image-preview",
        "provider": "gemini",
        "is_public": True,
        "workflow": {
            "model": "gemini-2.5-flash-image-preview",
            "provider": "gemini",
            "prompt_template": "A flat-style illustration full of fun and surrealism, with an irregular, fine and dense noise texture on the background. The overall composition adopts a graffiti style and cartoonish feel, featuring rough, grainy lines, and the saturated colors create a warm and humorous atmosphere. The main character's image and movements are designed based on {prompt}. The main title \"{prompt}\" uses an irregular white hand-drawn font with rough, grainy lines.",
            "negative_prompt": "realistic, photography, clean, minimal",
            "prompt_placeholder": "Describe your event or character (e.g., 'music festival', 'coffee shop opening')",
            "supports_input_images": False,
            "max_input_images": 0,
        },
    },
    {
        "id": "cute_3d_icon",
        "name": "3D Cute Icon",
        "description": "Transform images into playful chunky 3D aesthetic icons with soft matte plastic finish. Perfect for UI/UX design and app icons.",
        "category": "Icon Design",
        "thumbnail": None,
        "model": "gemini-2.5-flash-image-preview",
        "provider": "gemini",
        "is_public": True,
        "workflow": {
            "model": "gemini-2.5-flash-image-preview",
            "provider": "gemini",
            "prompt_template": "{prompt}, neutral color tones, Playful Chunky 3D Aesthetic with soft matte plastic or rubbery polymer material. Rounded edges and inflated volumes with smooth, toy-like finish. Studio diffused light with medium intensity, soft base shadows, and gentle gloss on curves. Color palette: #f6f6f6, #3a3a3a, #f05423, #ff875d, #b0b0b0. Solid #f9f9f9 background. 3D cartoon realism, UI icon pack aesthetic, inflated minimalism, soft tech look, playful volume modeling.",
            "negative_prompt": "realistic, flat, 2D, rough texture, dark",
            "prompt_placeholder": "Describe your icon (e.g., 'smartphone', 'coffee cup', 'music note')",
            "supports_input_images": True,
            "max_input_images": 1,
        },
    },
        {
            "id": "emo_noir",
            "name": "Emo Noir",
            "description": "A black-and-white aesthetic portrait of a stylish person as in the image attached (use the image with accurate face 100%) standards on the wall with dramatic lighting.",
            "category": "Portrait Art",
            "thumbnail": None,
            "model": "gemini-2.5-flash-image-preview",
            "provider": "gemini",
            "is_public": True,
            "workflow": {
                "model": "gemini-2.5-flash-image-preview",
                "provider": "gemini",
                "prompt_template": "A black-and-white aesthetic portrait of a stylish person as in the image attached (use the image with accurate face 100%) standing against a wall with dramatic lighting. Wearing an oversized dark coat, with messy, voluminous hair partially covering his face. His pose is emotional and introspective and confident. Shadows from a window fall across the wall behind him, creating a moody and artistic atmosphere. The overall vibe is mysterious, emotional.",
                "negative_prompt": "",
                "prompt_placeholder": "Describe the person's features or mood (e.g., 'a thoughtful expression', 'a determined gaze')",
                "supports_input_images": True,
                "max_input_images": 1,
        },
    },
    {
        "id": "professional_headshot",
        "name": "Professional Headshot",
        "description": "Transform your photo into a professional business headshot. Perfect for LinkedIn profiles and business cards.",
        "category": "Professional Portraits",
        "thumbnail": None,
        "model": "gemini-2.5-flash-image-preview",
        "provider": "gemini",
        "is_public": True,
        "workflow": {
            "model": "gemini-2.5-flash-image-preview",
            "provider": "gemini",
            "prompt_template": "Professional business headshot of the same person (face must remain 100% identical to the reference photo). {prompt}. Clean, modern office background with soft professional lighting. High-quality corporate photography style, sharp focus on the face, natural skin tones, confident expression. 8K professional DSLR quality, suitable for LinkedIn and business use.",
            "negative_prompt": "blurry, low quality, distorted face, different person, casual clothing, poor lighting",
            "prompt_placeholder": "Describe the professional attire (e.g., 'wearing navy blue business suit with white shirt')",
            "supports_input_images": True,
            "max_input_images": 1,
        },
    },
    # Persona Templates for Campaign Concept Generation
    {
        "id": "persona_bernbacher",
        "name": "Bernbacher",
        "description": "Creative, rebellious strategist from the school of Bill Bernbach. Focuses on surprising human truths and emotional benefits. Perfect for unconventional, scroll-stopping campaigns.",
        "category": "Campaign Personas",
        "thumbnail": None,  # Will auto-populate from gallery
        "model": "gpt-4.1",
        "provider": "openai",
        "is_public": True,
        "workflow": {
            "template_type": "campaign_persona",
            "persona": "bernbacher",
            "prompt_template": "{prompt}",
            "prompt_placeholder": "Enter your campaign brief (e.g., 'Create a campaign for a trading platform')",
        },
    },
    {
        "id": "persona_ogilvinator",
        "name": "Ogilvinator (The Strategist)",
        "description": "Strategic, benefit-focused architect inspired by David Ogilvy. Emphasizes product benefits, clarity, and sophisticated persuasion. Ideal for B2B and premium brands.",
        "category": "Campaign Personas",
        "thumbnail": None,
        "model": "gpt-4.1",
        "provider": "openai",
        "is_public": True,
        "workflow": {
            "template_type": "campaign_persona",
            "persona": "ogilvinator",
            "prompt_template": "{prompt}",
            "prompt_placeholder": "Enter your campaign brief",
        },
    },
    {
        "id": "persona_word_player",
        "name": "Word Player",
        "description": "Master of verbal craft and typography. Creates clever, witty copy where words are the hero. Perfect for brands that value intelligence and wordplay.",
        "category": "Campaign Personas",
        "thumbnail": None,
        "model": "gpt-4.1",
        "provider": "openai",
        "is_public": True,
        "workflow": {
            "template_type": "campaign_persona",
            "persona": "word_player",
            "prompt_template": "{prompt}",
            "prompt_placeholder": "Enter your campaign brief",
        },
    },
    {
        "id": "persona_storyteller",
        "name": "Storyteller",
        "description": "Warm, empathetic storyteller from the school of Leo Burnett. Finds the 'inherent drama' in products and builds brand mythos. Great for emotional, family-oriented campaigns.",
        "category": "Campaign Personas",
        "thumbnail": None,
        "model": "gpt-4.1",
        "provider": "openai",
        "is_public": True,
        "workflow": {
            "template_type": "campaign_persona",
            "persona": "storyteller",
            "prompt_template": "{prompt}",
            "prompt_placeholder": "Enter your campaign brief",
        },
    },
    {
        "id": "persona_scrollbreaker",
        "name": "Scrollbreaker",
        "description": "Performance-focused attention surgeon. Creates pattern-breaking concepts designed to stop the scroll. Optimized for social media metrics (CTR, thumb-stop rate).",
        "category": "Campaign Personas",
        "thumbnail": None,
        "model": "gpt-4.1",
        "provider": "openai",
        "is_public": True,
        "workflow": {
            "template_type": "campaign_persona",
            "persona": "scrollbreaker",
            "prompt_template": "{prompt}",
            "prompt_placeholder": "Enter your campaign brief",
        },
    },
    {
        "id": "persona_lifestyle",
        "name": "Lifestyle",
        "description": "Creative strategist focused on day-to-day lifestyle representation. Creates authentic, relatable campaigns that reflect real people's lives.",
        "category": "Campaign Personas",
        "thumbnail": None,
        "model": "gpt-4.1",
        "provider": "openai",
        "is_public": True,
        "workflow": {
            "template_type": "campaign_persona",
            "persona": "lifestyle",
            "prompt_template": "{prompt}",
            "prompt_placeholder": "Enter your campaign brief",
        },
    },
    {
        "id": "persona_persuader",
        "name": "Persuader (Psychology-Based)",
        "description": "Master of psychological influence techniques. Uses proven persuasion psychology from 'Hidden Persuasion: 33 Techniques' to create effective campaigns. Default persona.",
        "category": "Campaign Personas",
        "thumbnail": None,
        "model": "gpt-4.1",
        "provider": "openai",
        "is_public": True,
        "workflow": {
            "template_type": "campaign_persona",
            "persona": "persuader",
            "prompt_template": "{prompt}",
            "prompt_placeholder": "Enter your campaign brief",
        },
    },
]


@router.get("/list_templates")
async def list_templates():
    """Get all available templates (both predefined and user-created)"""
    from services.db_service import db_service
    from services.storage_service import storage_service
    
    # Ensure DEMO_TEMPLATES is properly initialized
    if not DEMO_TEMPLATES or len(DEMO_TEMPLATES) == 0:
        print("⚠️ DEMO_TEMPLATES is empty!")
    
    # Get user-created templates with error handling
    user_templates = []
    try:
        user_templates_raw = await db_service.get_user_templates()
        print(f"📦 Fetched {len(user_templates_raw)} raw user templates from database")
        # Process user templates to ensure workflow structure is correct
        for template in user_templates_raw:
            # Ensure canvas_data.workflow structure is properly set
            canvas_data = template.get("canvas_data", {})
            if isinstance(canvas_data, str):
                import json
                try:
                    canvas_data = json.loads(canvas_data)
                except:
                    canvas_data = {}
            
            # If this is a persona template, ensure it has the correct structure
            template_id = template.get("id", "")
            if template_id.startswith("persona_"):
                workflow = canvas_data.get("workflow", {})
                if not workflow.get("template_type"):
                    workflow["template_type"] = "campaign_persona"
                if not workflow.get("persona"):
                    # Extract persona key from template_id (persona_XXX -> XXX)
                    persona_key = template_id.replace("persona_", "")
                    workflow["persona"] = persona_key
                canvas_data["workflow"] = workflow
                template["canvas_data"] = canvas_data
            
            # Ensure template has workflow at top level (for frontend compatibility)
            if "workflow" not in template:
                template["workflow"] = canvas_data.get("workflow", {})
            
            # Ensure template has model and provider at top level (for frontend compatibility)
            if "model" not in template or not template.get("model"):
                template["model"] = canvas_data.get("model", "gpt-4.1")
            if "provider" not in template or not template.get("provider"):
                template["provider"] = canvas_data.get("provider", "openai")
            
            # Ensure required fields exist
            if "category" not in template or not template.get("category"):
                template["category"] = canvas_data.get("category", "Custom")
            if "description" not in template or not template.get("description"):
                template["description"] = canvas_data.get("description", "")
            
            user_templates.append(template)
    except Exception as e:
        print(f"⚠️  Error fetching user templates: {e}")
        import traceback
        traceback.print_exc()
    
    # Combine predefined templates with user templates
    all_templates = DEMO_TEMPLATES + user_templates
    
    # Debug: Log template counts
    print(f"📊 Template counts: {len(DEMO_TEMPLATES)} predefined + {len(user_templates)} user = {len(all_templates)} total")
    print(f"📋 Predefined template IDs: {[t.get('id') for t in DEMO_TEMPLATES[:5]]}")
    if user_templates:
        print(f"📋 User template IDs: {[t.get('id') for t in user_templates[:5]]}")
    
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
                        # Only use Supabase Storage URLs (no local fallback)
                        try:
                            # get_public_url is async and expects full path
                            thumbnail_url = await storage_service.get_public_url(f"canvases/{filename}")
                            template['thumbnail'] = thumbnail_url
                            print(f"📸 Auto-set thumbnail for '{template['name']}': {thumbnail_url[:60] if thumbnail_url else 'None'}...")
                        except Exception as e:
                            print(f"⚠️  Could not get Supabase URL for '{template['name']}': {e}")
                            # Leave thumbnail as None if not in Supabase Storage
            except Exception as e:
                print(f"⚠️  Could not load thumbnail for template '{template.get('name')}': {e}")
    
    # Final validation: ensure all templates have required fields
    validated_templates = []
    for template in all_templates:
        # Ensure all required fields exist
        if not template.get("id"):
            print(f"⚠️ Template missing ID: {template}")
            continue
        if not template.get("name"):
            print(f"⚠️ Template {template.get('id')} missing name")
            continue
        if not template.get("workflow"):
            print(f"⚠️ Template {template.get('id')} missing workflow")
            continue
        validated_templates.append(template)
    
    print(f"✅ Returning {len(validated_templates)} validated templates ({len(DEMO_TEMPLATES)} predefined + {len(user_templates)} user)")
    return validated_templates


@router.get("/list_canvas_templates")
async def list_canvas_templates():
    """Get all available canvas-based ad templates"""
    return CANVAS_AD_TEMPLATES


@router.get("/canvas_templates/{template_id}")
async def get_canvas_template(template_id: str):
    """Get a specific canvas template by ID"""
    for template in CANVAS_AD_TEMPLATES:
        if template["id"] == template_id:
            return template
    
    raise HTTPException(status_code=404, detail="Canvas template not found")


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
    """
    Apply a template to format a prompt
    Returns the formatted prompt and template configuration
    """
    from services.db_service import db_service
    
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
    
    data = await request.json()
    user_prompt = data.get("prompt", "")
    
    # Apply template to format prompt
    workflow = template.get("workflow", {})
    template_type = workflow.get("template_type", "image")
    prompt_template = workflow.get("prompt_template", "{prompt}")
    
    # ✅ SECURITY: Validate template string to prevent injection attacks
    try:
        validate_template_string(prompt_template)
    except ValueError as e:
        logger.error(f"❌ Unsafe template detected: {e}")
        raise HTTPException(status_code=400, detail=f"Unsafe template detected: {str(e)}")
    
    # Handle Ogilvy campaign concepts template with structured inputs
    if template_type == "campaign_concepts" or template_id == "ogilvy_campaign_concepts":
        # Extract structured inputs from request
        campaign_topic = data.get("campaign_topic", user_prompt or "")
        core_benefits = data.get("core_benefits", "")
        audience = data.get("audience", "")
        proof_elements = data.get("proof_elements", "")
        props_requirements = data.get("props_requirements", "")
        placement = data.get("placement", "print")
        allow_symbolic = data.get("allow_symbolic", "No")
        num_concepts = data.get("num_concepts", 6)
        
        # ✅ SECURITY: Use safe_format_template instead of .format() to prevent format string injection
        try:
            final_prompt = safe_format_template(
                prompt_template,
                campaign_topic=campaign_topic,
                core_benefits=core_benefits,
                audience=audience,
                proof_elements=proof_elements,
                props_requirements=props_requirements,
                placement=placement,
                allow_symbolic=allow_symbolic,
                num_concepts=num_concepts
            )
        except ValueError as e:
            logger.error(f"❌ Template formatting failed: {e}")
            raise HTTPException(status_code=400, detail=f"Template formatting error: {str(e)}")
    elif "{prompt}" in prompt_template:
        if not user_prompt:
            raise HTTPException(status_code=400, detail="Prompt is required")
        final_prompt = prompt_template.replace("{prompt}", user_prompt)
    elif "{subject}" in prompt_template:
        if not user_prompt:
            raise HTTPException(status_code=400, detail="Prompt is required")
        final_prompt = prompt_template.replace("{subject}", user_prompt)
    else:
        if not user_prompt:
            raise HTTPException(status_code=400, detail="Prompt is required")
        final_prompt = f"{prompt_template} {user_prompt}"
    
    return {
        "template_id": template_id,
        "template_name": template["name"],
        "original_prompt": user_prompt,
        "final_prompt": final_prompt,
        "workflow": workflow,
        "status": "ready",
    }


@router.post("/{template_id}/generate")
async def generate_template_asset(template_id: str, request: Request):
    """
    Generate a single image from template and auto-save to gallery.
    Supports up to 3 input images for Gemini 3 Pro (Nano Banana Pro).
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
    user_prompt = data.get("prompt", "").strip()
    input_images = data.get("input_images", [])  # List of image file paths or base64
    
    # Handle preloaded images from template workflow
    workflow = template.get("workflow", {})
    preloaded_images = workflow.get("preloaded_images", [])
    
    # Combine user input images with preloaded images
    all_input_images = input_images.copy()
    if preloaded_images:
        for preloaded_img in preloaded_images:
            if preloaded_img.get("url"):
                all_input_images.append(preloaded_img["url"])
    
    # ✅ FIX: Prompt is optional when reference images are provided
    if not user_prompt and not all_input_images:
        raise HTTPException(status_code=400, detail="Prompt or reference image is required")
    
    # Validate input images (max 3 for Gemini)
    if all_input_images and len(all_input_images) > 3:
        all_input_images = all_input_images[:3]
    
    # Apply template to format prompt
    workflow = template.get("workflow", {})
    prompt_template = workflow.get("prompt_template", "{prompt}")
    
    # ✅ SECURITY: Validate template string to prevent injection attacks
    try:
        validate_template_string(prompt_template)
    except ValueError as e:
        logger.error(f"❌ Unsafe template detected: {e}")
        raise HTTPException(status_code=400, detail=f"Unsafe template detected: {str(e)}")
    
    # Handle prompt template replacement
    if user_prompt:
        if "{prompt}" in prompt_template:
            final_prompt = prompt_template.replace("{prompt}", user_prompt)
        elif "{subject}" in prompt_template:
            final_prompt = prompt_template.replace("{subject}", user_prompt)
        else:
            final_prompt = f"{prompt_template} {user_prompt}"
    else:
        # No user prompt, use template as-is (for image-only generation)
        # Remove placeholder if present
        final_prompt = prompt_template.replace("{prompt}", "").replace("{subject}", "").strip()
    
    # Get model and provider info
    # Default to Gemini 3 Pro (Nano Banana Pro) as requested
    default_model = "gemini-3-pro-image-preview"
    default_provider = "google"
    
    provider = workflow.get("provider", template.get("provider", default_provider))
    model = workflow.get("model", template.get("model", default_model))
    
    # Force migration from old gemini provider to google provider
    if provider == 'gemini':
        provider = 'google'
        # Default upgrade to v3
        if model == 'gemini-2.5-flash-image-preview':
             model = 'gemini-3-pro-image-preview'
    
    # Fallback/Override logic
    if "freepik" in model:
        provider = "freepik"
    elif "flux" in model or "recraft" in model or "ideogram" in model:
        provider = "replicate"
    elif "imagen" in model or "gemini" in model or "nano" in model:
        provider = "google"
        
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
        if all_input_images:
            print(f"   📷 Using {len(all_input_images)} input images (including preloaded)")
        result_message = await generate_image_with_provider(
            canvas_id=canvas_id,
            session_id=session_id,
            provider=provider,
            model=model,
            prompt=final_prompt,
            aspect_ratio=aspect_ratio,
            input_images=all_input_images if all_input_images else None,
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
        
        # Auto-save to gallery with environment-based storage
        import os
        environment = os.getenv('ENVIRONMENT', 'dev')
        is_local = environment in ['local', 'development']
        
        # 🎯 Get proper URL (Supabase Storage if available) - BEFORE saving to DB
        from services.storage_service import storage_service
        storage_url = None
        image_url = f"/api/file/{filename}"  # Default fallback
        
        try:
            # get_public_url is async and expects full path
            image_url = await storage_service.get_public_url(f"canvases/{filename}")
            storage_url = image_url
            print(f"✅ Supabase Storage URL: {storage_url[:100] if storage_url else 'None'}...")
        except Exception as e:
            # Fallback to local URL
            print(f"⚠️ Supabase URL failed, using local fallback: {e}")
            image_url = f"/api/file/{filename}"
            storage_url = None
        
        if is_local:
            # LOCAL: Save without storage URL (original behavior)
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
        else:
            # DEV/PROD: Save with Supabase Storage URL (enhanced behavior)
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
                height=height,
                storage_url=storage_url,  # Supabase Storage URL
                storage_bucket='images',
                storage_path=f"canvases/{filename}"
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
            "url": storage_url if storage_url else image_url,  # Prioritize Supabase URL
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
    
    # Get template
    template = next((t for t in DEMO_TEMPLATES if t["id"] == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Parse request
    data = await request.json()
    variations = data.get("variations", [])
    
    if not variations:
        raise HTTPException(status_code=400, detail="No variations provided")
    
    # Save each variation
    saved_assets = []
    for variation in variations:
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
    from services.storage_service import storage_service
    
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
    # Check if this is a predefined template (exists in DEMO_TEMPLATES)
    predefined_template_ids = [t["id"] for t in DEMO_TEMPLATES]
    
    if template_id in predefined_template_ids:
        # For predefined templates, use sample gallery images from Supabase Storage
        assets = await _get_sample_gallery_assets(template_id, limit, offset)
        total_count = len(assets)
    else:
        # For user templates, try to get from database
        try:
            assets = await db_service.get_template_assets(template_id, limit, offset)
            total_count = await db_service.get_template_asset_count(template_id)
        except Exception as e:
            print(f"⚠️  Error fetching template assets from database: {e}")
            assets = []
            total_count = 0
    
    # 🎯 FIX: Convert file_path to proper URLs (Supabase Storage only)
    for asset in assets:
        filename = asset.get('file_path', '')
        if filename:
            # Only use Supabase Storage URLs (no local fallback)
            try:
                # get_public_url is async and expects full path
                supabase_url = await storage_service.get_public_url(f"canvases/{filename}")
                asset['url'] = supabase_url
                asset['storage_url'] = supabase_url
            except Exception as e:
                # If not in Supabase Storage, set to None
                print(f"⚠️  File not in Supabase Storage: {filename} - {e}")
                asset['url'] = None
                asset['storage_url'] = None
        else:
            asset['url'] = None
            asset['storage_url'] = None
    
    return {
        "template_id": template_id,
        "template_name": template["name"],
        "total_count": total_count,
        "assets": assets,
        "limit": limit,
        "offset": offset,
    }


@router.post("/create")
async def create_template(request_data: CreateTemplateRequest):
    """Create a new template"""
    from services.db_service import db_service
    from services.config_service import FILES_DIR
    import os
    import base64
    
    try:
        # ✅ SECURITY: Validate user-provided template to prevent injection attacks
        template_data_dict = {
            "workflow": request_data.workflow,
        }
        try:
            validate_user_template(template_data_dict)
        except ValueError as e:
            logger.error(f"❌ Unsafe user template detected: {e}")
            raise HTTPException(status_code=400, detail=f"Unsafe template: {str(e)}")
        
        # Generate template ID
        # For persona templates, use persona_ prefix; otherwise use user_ prefix
        workflow_type = request_data.workflow.get("template_type", "")
        if workflow_type == "campaign_persona":
            # Extract persona key from workflow or generate one
            persona_key = request_data.workflow.get("persona", "")
            if not persona_key:
                # Generate persona key from name (lowercase, replace spaces with underscores)
                persona_key = request_data.name.lower().replace(" ", "_").replace("-", "_")
                # Remove special characters
                persona_key = "".join(c for c in persona_key if c.isalnum() or c == "_")
            template_id = f"persona_{persona_key}"
        else:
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
        # Convert template_data to format expected by create_user_template
        # For persona templates, store the persona_prompt_template in workflow
        workflow_data = request_data.workflow.copy()
        if request_data.persona_prompt_template:
            # Store the full persona prompt template in workflow for custom personas
            workflow_data["persona_prompt_template"] = request_data.persona_prompt_template
        
        canvas_data = {
            "model": request_data.model,
            "provider": request_data.provider,
            "workflow": workflow_data,
            "category": request_data.category or "Custom",
            "description": request_data.description or "",
        }
        
        await db_service.create_user_template(
            template_id=template_id,
            name=request_data.name,
            description=request_data.description or "",
            thumbnail=thumbnail_url or "",
            canvas_id=None,
            session_id=None,
            messages=[],  # No messages for custom templates
            canvas_data=canvas_data,
            category=request_data.category or "Custom",
            tags=request_data.tags or [],
            is_public=request_data.is_public
        )
        
        return {
            "status": "success",
            "template_id": template_id,
            "message": "Template created successfully",
            "template": template_data,
        }
        
    except Exception as e:
        print(f"❌ Error creating template: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to create template: {str(e)}")


@router.post("/{canvas_id}/save-as-template")
async def save_canvas_as_template(canvas_id: str, request_data: CreateUserTemplateRequest):
    """Save a canvas as a reusable template"""
    from services.db_service import db_service
    
    try:
        # Generate template ID
        template_id = f"user_{nanoid_generate()}"
        
        # Get canvas data if canvas_id provided
        canvas_data = None
        if request_data.canvas_id:
            canvas_info = await db_service.get_canvas_data(request_data.canvas_id)
            if canvas_info:
                canvas_data = canvas_info.get('data', {})
        
        await db_service.create_user_template(
            template_id=template_id,
            name=request_data.name,
            description=request_data.description or "",
            thumbnail=request_data.thumbnail or "",
            canvas_id=request_data.canvas_id,
            session_id=request_data.session_id,
            messages=request_data.messages or [],
            canvas_data=request_data.canvas_data or canvas_data or {},
            category=request_data.category or "User Created",
            tags=request_data.tags or [],
            is_public=False
        )
        
        return {
            "status": "success",
            "template_id": template_id,
            "message": "Canvas saved as template successfully",
        }
        
    except Exception as e:
        print(f"❌ Error saving canvas as template: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to save template: {str(e)}")


@router.delete("/{template_id}/assets/{asset_id}")
async def delete_template_asset(template_id: str, asset_id: str):
    """Delete a template asset (generated image)"""
    from services.db_service import db_service
    
    try:
        # Delete from database
        await db_service.delete_template_asset(asset_id)
        
        # TODO: Also delete from Supabase Storage if needed
        # This would require knowing the file_path from the database first
        
        return {
            "status": "success",
            "message": "Image deleted successfully",
        }
    except Exception as e:
        print(f"❌ Error deleting asset: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete image: {str(e)}")


@router.delete("/{template_id}")
async def delete_template(template_id: str):
    """Delete a user-created template"""
    from services.db_service import db_service
    
    # Only allow deleting user templates (not predefined ones)
    if not template_id.startswith('user_'):
        raise HTTPException(status_code=403, detail="Cannot delete predefined templates")
    
    try:
        await db_service.delete_user_template(template_id)
        return {
            "status": "success",
            "message": "Template deleted successfully",
        }
    except Exception as e:
        print(f"❌ Error deleting template: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete template: {str(e)}")
