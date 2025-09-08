#!/usr/bin/env python3
"""
Fintech 3D Icon Design Assistant Tool

This tool generates Imagen 4 prompts for creating 3D fintech icons based on:
1. Design brief analysis
2. 3D asset inventory matching
3. Background color selection
4. Visual style consistency
"""

import json
import re
from typing import Dict, Any, Optional, List, ClassVar
from langchain.tools import BaseTool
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


class Fintech3DIconGenerator(BaseTool):
    """Generate Imagen 4 prompts for 3D fintech icons"""

    name: str = "generate_fintech_3d_icon"
    description: str = """
    Generate Imagen 4 prompts for creating 3D fintech icons based on design briefs.
    
    This tool analyzes design briefs, matches them to existing 3D asset inventory,
    and generates prompts for creating consistent, professional 3D fintech icons.
    
    Input should include:
    - brief: Design brief describing the concept
    - background_color: One of 'Coral', 'White', or 'Dark'
    - custom_object: Optional custom object description
    """

    # 3D Asset Inventory
    INVENTORY: ClassVar[Dict[str, Dict[str, str]]] = {
        "currencies": {
            "dollar_sign": "dollar sign",
            "euro_sign": "euro sign",
            "yen_sign": "yen sign",
            "pound_sign": "pound sign",
        },
        "crypto": {
            "bitcoin_symbol": "bitcoin symbol",
            "ethereum_symbol": "ethereum symbol",
            "ripple_logo": "ripple logo",
            "litecoin_symbol": "litecoin symbol",
        },
        "commodities": {
            "gold_bar": "gold bar",
            "silver_bar": "silver bar",
            "copper_bar": "copper bar",
            "oil_barrel": "oil barrel",
        },
        "markets_etfs": {
            "agg_coin": "AGG coin",
            "xlk_token": "XLK token",
            "dia_token": "DIA token",
            "wall_street_sign": "Wall Street sign",
            "us500_flag": "US500 flag",
            "japan225_flag": "Japan225 flag",
        },
        "status_utility": {
            "trophy": "trophy",
            "shield": "shield",
            "top_10_badge": "top 10 badge",
            "verified_checkmark": "verified checkmark",
            "clock": "clock",
            "podium": "podium",
        },
        "ui_elements": {
            "toggle": "toggle",
            "slider": "slider",
            "color_palette": "color palette",
            "bell": "bell",
            "layout_grid": "layout grid",
        },
        "math_data": {
            "number_1": "number 1",
            "number_3": "number 3",
            "number_30_percent": "number 30%",
            "number_128k": "number 128K",
            "plus_sign": "plus sign",
            "division_sign": "division sign",
        },
        "miscellaneous": {
            "apple_logo": "Apple logo",
            "nvidia_logo": "Nvidia logo",
            "amazon_logo": "Amazon logo",
            "chat_bubble": "chat bubble",
            "wallet": "wallet",
            "at_symbol": "at symbol",
            "smartphone": "smartphone",
        },
    }

    # Background color mappings
    BACKGROUND_COLORS: ClassVar[Dict[str, Dict[str, str]]] = {
        "coral": {"name": "coral red", "hex": "#ff444f"},
        "white": {"name": "white", "hex": "#ffffff"},
        "dark": {"name": "dark", "hex": "#181C25"},
    }

    def _analyze_brief(self, brief: str) -> Dict[str, Any]:
        """Analyze the design brief to understand the concept"""
        brief_lower = brief.lower()

        # Keywords for different categories with weights
        keywords = {
            "crypto": [
                "crypto",
                "cryptocurrency",
                "bitcoin",
                "ethereum",
                "blockchain",
                "digital currency",
                "token",
                "btc",
                "eth",
            ],
            "currencies": [
                "currency",
                "money",
                "dollar",
                "euro",
                "yen",
                "pound",
                "cash",
                "payment",
                "usd",
                "eur",
                "jpy",
                "gbp",
            ],
            "commodities": [
                "gold",
                "silver",
                "copper",
                "oil",
                "commodity",
                "trading",
                "precious",
                "metal",
                "petroleum",
            ],
            "markets_etfs": [
                "market",
                "etf",
                "stock",
                "trading",
                "portfolio",
                "investment",
                "wall street",
                "index",
            ],
            "status_utility": [
                "achievement",
                "success",
                "verified",
                "status",
                "time",
                "ranking",
                "performance",
                "trophy",
                "winner",
            ],
            "ui_elements": [
                "interface",
                "control",
                "setting",
                "notification",
                "layout",
                "toggle",
                "slider",
                "switch",
            ],
            "math_data": [
                "number",
                "percentage",
                "calculation",
                "data",
                "statistics",
                "figure",
                "value",
                "digit",
            ],
            "miscellaneous": [
                "company",
                "brand",
                "communication",
                "device",
                "technology",
                "apple",
                "nvidia",
                "amazon",
            ],
        }

        # Find matching category with weighted scoring
        best_match = None
        best_score = 0

        for category, category_keywords in keywords.items():
            score = 0
            for keyword in category_keywords:
                if keyword in brief_lower:
                    # Give higher weight to exact matches
                    if keyword in brief_lower.split():
                        score += 2
                    else:
                        score += 1

            if score > best_score:
                best_score = score
                best_match = category

        return {
            "category": best_match,
            "confidence": best_score,
            "brief_analysis": brief,
        }

    def _find_matching_object(
        self, brief: str, category: Optional[str] = None
    ) -> Optional[str]:
        """Find the best matching object from inventory"""
        brief_lower = brief.lower()

        # If category is specified, search within that category
        if category and category in self.INVENTORY:
            category_objects = self.INVENTORY[category]
        else:
            # Search all categories
            category_objects = {}
            for cat_objects in self.INVENTORY.values():
                category_objects.update(cat_objects)

        # Find best match
        best_match = None
        best_score = 0

        for object_key, object_name in category_objects.items():
            # Check if object name appears in brief
            if object_name.lower() in brief_lower:
                return object_name

            # Check for partial matches and synonyms
            object_words = object_name.lower().split()
            brief_words = brief_lower.split()

            # Create synonyms for better matching
            synonyms = {
                "bitcoin": ["crypto", "cryptocurrency", "btc"],
                "dollar": ["payment", "money", "cash", "usd"],
                "euro": ["eur", "european"],
                "yen": ["japanese", "jpy"],
                "pound": ["british", "gbp"],
                "gold": ["precious", "metal"],
                "silver": ["precious", "metal"],
                "oil": ["petroleum", "crude"],
                "trophy": ["achievement", "success", "winner", "performance"],
                "shield": ["security", "protection", "safety"],
                "verified": ["checkmark", "verified", "approved"],
                "clock": ["time", "schedule", "timing"],
                "podium": ["ranking", "position", "leaderboard"],
                "toggle": ["switch", "control", "setting"],
                "slider": ["control", "adjustment", "setting"],
                "bell": ["notification", "alert", "reminder"],
                "wallet": ["payment", "money", "storage"],
                "smartphone": ["mobile", "phone", "device"],
                "chat": ["message", "communication", "support"],
                "number": ["digit", "figure", "value"],
                "plus": ["add", "addition", "positive"],
                "division": ["divide", "split", "separate"],
            }

            # Check for synonym matches
            for word in object_words:
                if word in synonyms:
                    for synonym in synonyms[word]:
                        if synonym in brief_words:
                            return object_name

            # Check for partial word matches
            score = sum(
                1
                for word in object_words
                if any(word in brief_word for brief_word in brief_words)
            )
            if score > best_score:
                best_score = score
                best_match = object_name

        return best_match

    def _validate_background_color(self, color: str) -> Dict[str, str]:
        """Validate and return background color information"""
        color_lower = color.lower()

        if color_lower in self.BACKGROUND_COLORS:
            return self.BACKGROUND_COLORS[color_lower]
        else:
            # Default to white if invalid
            return self.BACKGROUND_COLORS["white"]

    def _generate_imagen_prompt(
        self, object_name: str, background_info: Dict[str, str]
    ) -> str:
        """Generate the Imagen 4 prompt"""
        return f"""A single {object_name}, designed in a highly polished chrome 3D style.
Perspective is angled or semi-isometric. Icon is centered on a flat, solid {background_info['name']} background ({background_info['hex']}), with no gradient or texture.
Style is clean, metallic, and high-gloss, with smooth or beveled edges.
Do not include shadows or text. The object must visually match a premium fintech 3D icon design — minimalistic, modern, and professional."""

    def _run(
        self, brief: str, background_color: str, custom_object: Optional[str] = None
    ) -> str:
        """Main execution method"""
        try:
            # Validate background color
            background_info = self._validate_background_color(background_color)

            # Analyze brief
            analysis = self._analyze_brief(brief)

            # Determine object
            if custom_object:
                object_name = custom_object
                source = "custom"
            else:
                object_name = self._find_matching_object(
                    brief, analysis.get("category")
                )
                source = "inventory" if object_name else "invented"

                # If no match found, invent a suitable object
                if not object_name:
                    # Extract key concept from brief
                    words = brief.lower().split()
                    key_concepts = [word for word in words if len(word) > 3]
                    if key_concepts:
                        object_name = f"{key_concepts[0]} icon"
                    else:
                        object_name = "fintech icon"

            # Generate prompt
            imagen_prompt = self._generate_imagen_prompt(object_name, background_info)

            # Create response
            response = {
                "imagen_prompt": imagen_prompt,
                "object_name": object_name,
                "background_color": background_info,
                "source": source,
                "analysis": analysis,
            }

            return json.dumps(response, indent=2)

        except Exception as e:
            return json.dumps(
                {
                    "error": f"Failed to generate fintech 3D icon prompt: {str(e)}",
                    "imagen_prompt": "A single fintech icon, designed in a highly polished chrome 3D style. Perspective is angled or semi-isometric. Icon is centered on a flat, solid white background (#ffffff), with no gradient or texture. Style is clean, metallic, and high-gloss, with smooth or beveled edges. Do not include shadows or text. The object must visually match a premium fintech 3D icon design — minimalistic, modern, and professional.",
                },
                indent=2,
            )

    async def _arun(
        self, brief: str, background_color: str, custom_object: Optional[str] = None
    ) -> str:
        """Async version of the tool"""
        return self._run(brief, background_color, custom_object)


# Create the tool instance
fintech_3d_icon_generator = Fintech3DIconGenerator()


def generate_fintech_3d_icon(
    brief: str, background_color: str, custom_object: Optional[str] = None
) -> Dict[str, Any]:
    """
    Generate Imagen 4 prompt for 3D fintech icon

    Args:
        brief: Design brief describing the concept
        background_color: Background color ('Coral', 'White', or 'Dark')
        custom_object: Optional custom object description

    Returns:
        Dict containing the Imagen 4 prompt and metadata
    """
    result = fintech_3d_icon_generator._run(brief, background_color, custom_object)
    return json.loads(result)


# Example usage
if __name__ == "__main__":
    # Test the tool
    test_brief = "Create an icon for cryptocurrency trading feature"
    test_background = "Dark"

    result = generate_fintech_3d_icon(test_brief, test_background)
    print("Test Result:")
    print(json.dumps(result, indent=2))
