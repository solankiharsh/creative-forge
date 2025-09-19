#!/usr/bin/env python3
"""
Fintech 3D Icon Design Assistant Tool - FIXED VERSION

This tool generates Imagen 4 prompts for creating 3D fintech icons based on:
1. Design brief analysis
2. 3D asset inventory matching
3. Background color selection
4. Visual style consistency
"""

import json
import re
from typing import Dict, Any, Optional, List, ClassVar
from langchain_core.tools import tool
from pydantic import BaseModel, Field


class FintechIconInput(BaseModel):
    """Input model for fintech 3D icon generation"""

    brief: str = Field(
        ..., description="Design brief describing the concept or feature"
    )
    background_color: str = Field(
        ..., description="Background color: 'Coral', 'White', or 'Dark'"
    )
    custom_object: Optional[str] = Field(
        None, description="Custom object description if not in inventory"
    )


@tool("generate_fintech_3d_icon", description="Generate Imagen 4 prompts for creating 3D fintech icons based on design briefs. This tool analyzes design briefs, matches them to existing 3D asset inventory, and generates prompts for creating consistent, professional 3D fintech icons.", args_schema=FintechIconInput)
async def generate_fintech_3d_icon(
    brief: str,
    background_color: str,
    custom_object: Optional[str] = None,
) -> str:
    """Generate Imagen 4 prompts for 3D fintech icons"""
    
    # 3D Asset Inventory
    INVENTORY = {
        "payment": {
            "object": "credit card",
            "description": "3D credit card with metallic finish, embossed numbers, and subtle shadows"
        },
        "wallet": {
            "object": "digital wallet",
            "description": "3D smartphone with wallet app interface, glowing screen, and modern design"
        },
        "banking": {
            "object": "bank building",
            "description": "3D minimalist bank building with glass facade and modern architecture"
        },
        "investment": {
            "object": "trending chart",
            "description": "3D bar chart with upward trending bars, gradient colors, and depth"
        },
        "crypto": {
            "object": "bitcoin coin",
            "description": "3D golden bitcoin coin with metallic texture and subtle reflections"
        },
        "insurance": {
            "object": "shield",
            "description": "3D protective shield with gradient colors and modern geometric design"
        },
        "loan": {
            "object": "handshake",
            "description": "3D handshake gesture with professional styling and trust elements"
        },
        "savings": {
            "object": "piggy bank",
            "description": "3D modern piggy bank with clean lines and contemporary design"
        },
        "budget": {
            "object": "pie chart",
            "description": "3D pie chart with segmented sections and vibrant colors"
        },
        "transfer": {
            "object": "arrows",
            "description": "3D circular arrows indicating money transfer with smooth motion"
        }
    }
    
    # Background color mappings
    BACKGROUND_COLORS = {
        "Coral": "warm coral gradient background",
        "White": "clean white background with subtle shadows",
        "Dark": "dark gradient background with modern styling"
    }
    
    # Analyze the brief to find matching inventory items
    brief_lower = brief.lower()
    matched_items = []
    
    for key, item in INVENTORY.items():
        if key in brief_lower or any(word in brief_lower for word in key.split()):
            matched_items.append(item)
    
    # If no matches found, use custom object or default
    if not matched_items:
        if custom_object:
            matched_items.append({
                "object": custom_object,
                "description": f"3D {custom_object} with modern fintech styling"
            })
        else:
            matched_items.append({
                "object": "financial icon",
                "description": "3D financial icon with professional styling"
            })
    
    # Select the best match
    selected_item = matched_items[0]
    
    # Generate the prompt
    background_desc = BACKGROUND_COLORS.get(background_color, "clean background")
    
    prompt = f"""Create a professional 3D fintech icon featuring {selected_item['description']}. 
    
    Design requirements:
    - {background_desc}
    - Modern, minimalist 3D design
    - Professional fintech aesthetic
    - High-quality rendering with proper lighting
    - Clean, scalable icon design
    - Subtle shadows and depth
    
    Style: Corporate, professional, modern fintech branding
    Quality: High-resolution, 3D rendered, commercial use ready"""
    
    return prompt


# Export the tool
__all__ = ["generate_fintech_3d_icon"]
