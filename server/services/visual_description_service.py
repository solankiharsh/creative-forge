"""
Visual Description Generation Service
Generates visual descriptions for ad creatives and marketing materials.
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class VisualStyle(Enum):
    PROFESSIONAL = "professional"
    MODERN = "modern"
    MINIMALIST = "minimalist"
    BOLD = "bold"
    ELEGANT = "elegant"
    PLAYFUL = "playful"
    TRUSTWORTHY = "trustworthy"
    INNOVATIVE = "innovative"

class ColorScheme(Enum):
    BLUE_DOMINANT = "blue_dominant"
    GREEN_DOMINANT = "green_dominant"
    RED_DOMINANT = "red_dominant"
    NEUTRAL = "neutral"
    HIGH_CONTRAST = "high_contrast"
    PASTEL = "pastel"
    MONOCHROME = "monochrome"

@dataclass
class VisualDescription:
    style: VisualStyle
    color_scheme: ColorScheme
    layout: str
    typography: str
    imagery: str
    composition: str
    mood: str
    target_audience: str
    platform_optimized: bool
    accessibility_notes: List[str]

class VisualDescriptionService:
    def __init__(self):
        self.style_templates = {
            VisualStyle.PROFESSIONAL: {
                "layout": "Clean grid layout with ample white space",
                "typography": "Sans-serif fonts, clear hierarchy",
                "imagery": "Professional headshots, business settings",
                "composition": "Balanced, structured, corporate feel",
                "mood": "Trustworthy, reliable, authoritative"
            },
            VisualStyle.MODERN: {
                "layout": "Asymmetric layouts with bold elements",
                "typography": "Modern sans-serif, varied weights",
                "imagery": "Contemporary lifestyle, technology",
                "composition": "Dynamic, energetic, forward-thinking",
                "mood": "Innovative, cutting-edge, progressive"
            },
            VisualStyle.MINIMALIST: {
                "layout": "Simple, uncluttered design",
                "typography": "Clean, minimal fonts",
                "imagery": "Simple graphics, negative space",
                "composition": "Focused, essential elements only",
                "mood": "Calm, focused, sophisticated"
            },
            VisualStyle.BOLD: {
                "layout": "Strong visual hierarchy, large elements",
                "typography": "Bold, impactful fonts",
                "imagery": "High contrast, dramatic visuals",
                "composition": "Powerful, attention-grabbing",
                "mood": "Confident, assertive, memorable"
            },
            VisualStyle.ELEGANT: {
                "layout": "Refined, sophisticated arrangement",
                "typography": "Serif fonts, elegant spacing",
                "imagery": "Luxury, premium aesthetics",
                "composition": "Graceful, refined, upscale",
                "mood": "Sophisticated, premium, exclusive"
            },
            VisualStyle.PLAYFUL: {
                "layout": "Fun, dynamic arrangements",
                "typography": "Rounded, friendly fonts",
                "imagery": "Bright colors, fun graphics",
                "composition": "Energetic, approachable, engaging",
                "mood": "Friendly, approachable, fun"
            },
            VisualStyle.TRUSTWORTHY: {
                "layout": "Stable, balanced composition",
                "typography": "Readable, professional fonts",
                "imagery": "Real people, authentic settings",
                "composition": "Reliable, secure, dependable",
                "mood": "Trustworthy, reliable, safe"
            },
            VisualStyle.INNOVATIVE: {
                "layout": "Creative, experimental arrangements",
                "typography": "Unique, creative fonts",
                "imagery": "Futuristic, tech-forward visuals",
                "composition": "Creative, original, groundbreaking",
                "mood": "Innovative, creative, forward-thinking"
            }
        }
        
        self.color_schemes = {
            ColorScheme.BLUE_DOMINANT: {
                "primary": "Deep blue (#1e3a8a)",
                "secondary": "Light blue (#3b82f6)",
                "accent": "White (#ffffff)",
                "description": "Professional, trustworthy, stable"
            },
            ColorScheme.GREEN_DOMINANT: {
                "primary": "Forest green (#166534)",
                "secondary": "Light green (#22c55e)",
                "accent": "White (#ffffff)",
                "description": "Growth, success, financial prosperity"
            },
            ColorScheme.RED_DOMINANT: {
                "primary": "Deep red (#dc2626)",
                "secondary": "Light red (#ef4444)",
                "accent": "White (#ffffff)",
                "description": "Urgency, attention, energy"
            },
            ColorScheme.NEUTRAL: {
                "primary": "Charcoal (#374151)",
                "secondary": "Light gray (#9ca3af)",
                "accent": "White (#ffffff)",
                "description": "Professional, balanced, versatile"
            },
            ColorScheme.HIGH_CONTRAST: {
                "primary": "Black (#000000)",
                "secondary": "White (#ffffff)",
                "accent": "Bright yellow (#fbbf24)",
                "description": "Bold, attention-grabbing, impactful"
            },
            ColorScheme.PASTEL: {
                "primary": "Soft blue (#93c5fd)",
                "secondary": "Soft pink (#f9a8d4)",
                "accent": "White (#ffffff)",
                "description": "Gentle, approachable, friendly"
            },
            ColorScheme.MONOCHROME: {
                "primary": "Black (#000000)",
                "secondary": "Gray (#6b7280)",
                "accent": "White (#ffffff)",
                "description": "Classic, timeless, sophisticated"
            }
        }
        
        self.platform_optimizations = {
            "facebook": {
                "aspect_ratio": "1.91:1 (1200x630px)",
                "text_overlay": "Minimal text overlay on images",
                "branding": "Include logo in corner"
            },
            "instagram": {
                "aspect_ratio": "1:1 (1080x1080px)",
                "text_overlay": "Text can be in caption",
                "branding": "Subtle branding, focus on aesthetics"
            },
            "linkedin": {
                "aspect_ratio": "1.91:1 (1200x630px)",
                "text_overlay": "Professional text styling",
                "branding": "Clear company branding"
            },
            "twitter": {
                "aspect_ratio": "16:9 (1200x675px)",
                "text_overlay": "Minimal, readable text",
                "branding": "Consistent brand colors"
            }
        }

    def generate_visual_description(self, ad_content: Dict[str, Any], 
                                  target_audience: str = "general",
                                  platform: str = "facebook") -> VisualDescription:
        """Generate visual description for ad content"""
        
        # Determine visual style based on content and audience
        style = self._determine_visual_style(ad_content, target_audience)
        
        # Determine color scheme
        color_scheme = self._determine_color_scheme(ad_content, target_audience)
        
        # Get style template
        style_template = self.style_templates[style]
        
        # Get color scheme details
        color_details = self.color_schemes[color_scheme]
        
        # Generate platform-specific optimizations
        platform_optimized = self._is_platform_optimized(platform)
        
        # Generate accessibility notes
        accessibility_notes = self._generate_accessibility_notes(style, color_scheme)
        
        return VisualDescription(
            style=style,
            color_scheme=color_scheme,
            layout=style_template["layout"],
            typography=style_template["typography"],
            imagery=style_template["imagery"],
            composition=style_template["composition"],
            mood=style_template["mood"],
            target_audience=target_audience,
            platform_optimized=platform_optimized,
            accessibility_notes=accessibility_notes
        )

    def _determine_visual_style(self, ad_content: Dict[str, Any], target_audience: str) -> VisualStyle:
        """Determine appropriate visual style based on content and audience"""
        content_text = f"{ad_content.get('headline', '')} {ad_content.get('description', '')}".lower()
        
        # Audience-based style selection
        if "beginner" in target_audience.lower():
            return VisualStyle.PLAYFUL
        elif "professional" in target_audience.lower() or "business" in target_audience.lower():
            return VisualStyle.PROFESSIONAL
        elif "expert" in target_audience.lower() or "advanced" in target_audience.lower():
            return VisualStyle.MODERN
        
        # Content-based style selection
        if any(word in content_text for word in ["learn", "education", "course", "training"]):
            return VisualStyle.TRUSTWORTHY
        elif any(word in content_text for word in ["innovative", "cutting-edge", "advanced", "technology"]):
            return VisualStyle.INNOVATIVE
        elif any(word in content_text for word in ["premium", "exclusive", "luxury", "elite"]):
            return VisualStyle.ELEGANT
        elif any(word in content_text for word in ["urgent", "limited", "act now", "don't miss"]):
            return VisualStyle.BOLD
        else:
            return VisualStyle.PROFESSIONAL

    def _determine_color_scheme(self, ad_content: Dict[str, Any], target_audience: str) -> ColorScheme:
        """Determine appropriate color scheme"""
        content_text = f"{ad_content.get('headline', '')} {ad_content.get('description', '')}".lower()
        
        # Audience-based color selection
        if "beginner" in target_audience.lower():
            return ColorScheme.PASTEL
        elif "professional" in target_audience.lower():
            return ColorScheme.BLUE_DOMINANT
        elif "expert" in target_audience.lower():
            return ColorScheme.NEUTRAL
        
        # Content-based color selection
        if any(word in content_text for word in ["growth", "success", "profit", "wealth"]):
            return ColorScheme.GREEN_DOMINANT
        elif any(word in content_text for word in ["urgent", "limited", "act now", "don't miss"]):
            return ColorScheme.RED_DOMINANT
        elif any(word in content_text for word in ["trust", "secure", "reliable", "safe"]):
            return ColorScheme.BLUE_DOMINANT
        else:
            return ColorScheme.NEUTRAL

    def _is_platform_optimized(self, platform: str) -> bool:
        """Check if platform has specific optimization requirements"""
        return platform.lower() in self.platform_optimizations

    def _generate_accessibility_notes(self, style: VisualStyle, color_scheme: ColorScheme) -> List[str]:
        """Generate accessibility recommendations"""
        notes = []
        
        # Color contrast notes
        if color_scheme == ColorScheme.HIGH_CONTRAST:
            notes.append("✅ High contrast colors for better readability")
        elif color_scheme == ColorScheme.PASTEL:
            notes.append("⚠️ Ensure sufficient contrast for text readability")
        
        # Style-specific notes
        if style == VisualStyle.MINIMALIST:
            notes.append("✅ Clean design reduces cognitive load")
        elif style == VisualStyle.BOLD:
            notes.append("⚠️ Ensure bold elements don't overwhelm content")
        
        # General accessibility notes
        notes.extend([
            "Use alt text for all images",
            "Ensure text is readable at small sizes",
            "Consider colorblind-friendly palettes",
            "Maintain consistent navigation patterns"
        ])
        
        return notes

    def get_platform_specifications(self, platform: str) -> Dict[str, Any]:
        """Get platform-specific visual specifications"""
        return self.platform_optimizations.get(platform.lower(), {
            "aspect_ratio": "16:9 (1920x1080px)",
            "text_overlay": "Standard text styling",
            "branding": "Standard branding guidelines"
        })

    def generate_visual_brief(self, visual_description: VisualDescription) -> str:
        """Generate a comprehensive visual brief"""
        color_details = self.color_schemes[visual_description.color_scheme]
        
        brief = f"""
VISUAL DESIGN BRIEF

Style: {visual_description.style.value.title()}
Color Scheme: {visual_description.color_scheme.value.replace('_', ' ').title()}
Target Audience: {visual_description.target_audience}

DESIGN SPECIFICATIONS:
- Layout: {visual_description.layout}
- Typography: {visual_description.typography}
- Imagery: {visual_description.imagery}
- Composition: {visual_description.composition}
- Mood: {visual_description.mood}

COLOR PALETTE:
- Primary: {color_details['primary']}
- Secondary: {color_details['secondary']}
- Accent: {color_details['accent']}
- Description: {color_details['description']}

ACCESSIBILITY NOTES:
{chr(10).join(f"- {note}" for note in visual_description.accessibility_notes)}

PLATFORM OPTIMIZATION:
- Optimized for platform: {'Yes' if visual_description.platform_optimized else 'No'}
"""
        
        return brief.strip()

# Create singleton instance
visual_description_service = VisualDescriptionService()
