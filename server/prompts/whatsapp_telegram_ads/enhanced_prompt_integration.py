"""
Integration utilities for enhanced image generation prompts.
Provides helpers to seamlessly blend design team's best practices into existing pipelines.
"""

from typing import Dict, Any, Optional, List


class EnhancedPromptBuilder:
    """
    Builder class for creating enhanced prompts with design team's technical specifications
    """
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        """Reset builder to default state"""
        self._main_subject = ""
        self._camera = {
            "angle": "",
            "lens": "",
            "direction": ""
        }
        self._spatial = {
            "foreground": "",
            "midground": "",
            "background": ""
        }
        self._materials = []
        self._lighting = {
            "direction": "",
            "quality": "",
            "effects": []
        }
        self._atmospheric = {
            "air_quality": "",
            "ambiance": "",
            "weather": ""
        }
        self._colors = {
            "coral_accent": "",
            "supporting": []
        }
        self._human_subjects = []
        self._scale = []
        self._exclusions = []
        self._production_quality = [
            "Photorealistic",
            "cinematic composition",
            "ultra-realistic textures",
            "highly detailed materials",
            "4k render quality",
            "cinematic lighting"
        ]
        return self
    
    def set_main_subject(self, subject: str):
        """Set the main subject/concept of the image"""
        self._main_subject = subject
        return self
    
    def set_camera(self, angle: str, lens: str = "", direction: str = ""):
        """
        Set camera perspective
        
        Examples:
            angle: "front-on view", "POV shot", "close-up", "wide shot", "aerial view"
            lens: "fish eye", "standard lens", "telephoto"
            direction: "from inside looking out", "viewed from behind"
        """
        self._camera["angle"] = angle
        if lens:
            self._camera["lens"] = lens
        if direction:
            self._camera["direction"] = direction
        return self
    
    def set_spatial_layout(self, foreground: str = "", midground: str = "", background: str = ""):
        """
        Define spatial layout of elements
        
        Examples:
            foreground: "2-3 sleek treadmills on glossy rubber floor"
            midground: "Open gym space with chrome equipment"
            background: "Floor-to-ceiling glass wall with city skyline"
        """
        if foreground:
            self._spatial["foreground"] = foreground
        if midground:
            self._spatial["midground"] = midground
        if background:
            self._spatial["background"] = background
        return self
    
    def add_materials(self, *materials: str):
        """
        Add material specifications
        
        Examples:
            "glossy chrome metal", "brushed steel", "premium dark rubber flooring",
            "smooth crystal-clear glass", "matte fabric", "polished wood"
        """
        self._materials.extend(materials)
        return self
    
    def set_lighting(self, direction: str, quality: str = "", effects: Optional[List[str]] = None):
        """
        Set lighting specifications
        
        Examples:
            direction: "sunlight streaming through glass", "warm backlight", "front-lit"
            quality: "soft", "diffused", "dramatic", "bright natural"
            effects: ["realistic reflections", "soft shadows", "subtle lens flare"]
        """
        self._lighting["direction"] = direction
        if quality:
            self._lighting["quality"] = quality
        if effects:
            self._lighting["effects"] = effects
        return self
    
    def set_atmospheric(self, air_quality: str = "", ambiance: str = "", weather: str = ""):
        """
        Set atmospheric details
        
        Examples:
            air_quality: "clear air", "slight haze", "dust particles visible"
            ambiance: "airy and spacious", "premium atmosphere", "intimate"
            weather: "bright blue daytime sky", "clear sunny day"
        """
        if air_quality:
            self._atmospheric["air_quality"] = air_quality
        if ambiance:
            self._atmospheric["ambiance"] = ambiance
        if weather:
            self._atmospheric["weather"] = weather
        return self
    
    def set_coral_accent(self, placement: str):
        """
        Set coral-red accent placement (REQUIRED for Deriv branding)
        
        Example:
            "Small coral-red towel on treadmill handlebar"
        """
        self._colors["coral_accent"] = f"#FF444F (coral-red) {placement}"
        return self
    
    def add_supporting_colors(self, *colors: str):
        """
        Add supporting color specifications
        
        Examples:
            "#177397 (deep teal blue)", "bright orange carrot", "dark charcoal fabric"
        """
        self._colors["supporting"].extend(colors)
        return self
    
    def add_human_subject(self, age: str = "", appearance: str = "", 
                         clothing: str = "", expression: str = "", action: str = ""):
        """
        Add human subject details
        
        Examples:
            age: "30-40 years", "mid-30s"
            appearance: "African American male, dark skin tone"
            clothing: "sleeveless gray athletic T-shirt, dark Bermuda-style workout pants"
            expression: "happy but not smiling", "focused concentration"
            action: "standing and texting on phone", "looking out toward vista"
        """
        subject = {}
        if age:
            subject["age"] = age
        if appearance:
            subject["appearance"] = appearance
        if clothing:
            subject["clothing"] = clothing
        if expression:
            subject["expression"] = expression
        if action:
            subject["action"] = action
        
        if subject:
            self._human_subjects.append(subject)
        return self
    
    def add_scale_modifiers(self, *modifiers: str):
        """
        Add scale and size specifications
        
        Examples:
            "2-3 sleek treadmills", "slightly smaller in size",
            "large floor-to-ceiling glass wall", "elegant proportions"
        """
        self._scale.extend(modifiers)
        return self
    
    def add_exclusions(self, *exclusions: str):
        """
        Add explicit exclusions
        
        Examples:
            "NO people", "NO text", "NO branding", "NO angled perspective",
            "NO cluttered backgrounds", "NO obstructions"
        """
        self._exclusions.extend(exclusions)
        return self
    
    def add_production_quality(self, *qualities: str):
        """
        Add additional production quality specifications
        
        Examples:
            "realistic reflections and soft shadows", "high-resolution",
            "subtle lens reflections", "cinematic contrast"
        """
        self._production_quality.extend(qualities)
        return self
    
    def build(self) -> str:
        """Build the complete enhanced prompt"""
        parts = []
        
        # Main subject
        if self._main_subject:
            parts.append(self._main_subject)
        
        # Camera perspective
        camera_parts = []
        if self._camera["angle"]:
            camera_parts.append(f"Camera: {self._camera['angle']}")
        if self._camera["lens"]:
            camera_parts.append(f"lens: {self._camera['lens']}")
        if self._camera["direction"]:
            camera_parts.append(f"{self._camera['direction']}")
        if camera_parts:
            parts.append(", ".join(camera_parts) + ".")
        
        # Spatial layout
        spatial_parts = []
        if self._spatial["foreground"]:
            spatial_parts.append(f"Foreground: {self._spatial['foreground']}")
        if self._spatial["midground"]:
            spatial_parts.append(f"Mid-ground: {self._spatial['midground']}")
        if self._spatial["background"]:
            spatial_parts.append(f"Background: {self._spatial['background']}")
        if spatial_parts:
            parts.append(" ".join(spatial_parts) + ".")
        
        # Materials & Textures
        if self._materials:
            parts.append(f"Materials & Textures: {', '.join(self._materials)}.")
        
        # Lighting
        lighting_parts = []
        if self._lighting["direction"]:
            lighting_parts.append(f"Direction: {self._lighting['direction']}")
        if self._lighting["quality"]:
            lighting_parts.append(f"quality: {self._lighting['quality']}")
        if self._lighting["effects"]:
            lighting_parts.append(f"effects: {', '.join(self._lighting['effects'])}")
        if lighting_parts:
            parts.append(f"Lighting: {', '.join(lighting_parts)}.")
        
        # Atmospheric
        atmo_parts = []
        if self._atmospheric["air_quality"]:
            atmo_parts.append(self._atmospheric["air_quality"])
        if self._atmospheric["ambiance"]:
            atmo_parts.append(self._atmospheric["ambiance"])
        if self._atmospheric["weather"]:
            atmo_parts.append(self._atmospheric["weather"])
        if atmo_parts:
            parts.append(f"Atmospheric: {', '.join(atmo_parts)}.")
        
        # Colors
        color_parts = []
        if self._colors["coral_accent"]:
            color_parts.append(f"Coral accent: {self._colors['coral_accent']}")
        if self._colors["supporting"]:
            color_parts.append(f"Supporting colors: {', '.join(self._colors['supporting'])}")
        if color_parts:
            parts.append(" ".join(color_parts) + ".")
        
        # Human subjects
        if self._human_subjects:
            for idx, subject in enumerate(self._human_subjects):
                human_parts = []
                if subject.get("age"):
                    human_parts.append(f"Age: {subject['age']}")
                if subject.get("appearance"):
                    human_parts.append(subject["appearance"])
                if subject.get("clothing"):
                    human_parts.append(f"wearing {subject['clothing']}")
                if subject.get("expression"):
                    human_parts.append(f"expression: {subject['expression']}")
                if subject.get("action"):
                    human_parts.append(f"action: {subject['action']}")
                if human_parts:
                    parts.append(f"Human subject {idx+1}: {', '.join(human_parts)}.")
        
        # Scale modifiers
        if self._scale:
            parts.append(f"Scale: {', '.join(self._scale)}.")
        
        # Exclusions
        if self._exclusions:
            parts.append(f"Exclusions: {', '.join(self._exclusions)}.")
        
        # Production quality
        if self._production_quality:
            parts.append(f"Production Quality: {', '.join(self._production_quality)}.")
        
        return " ".join(parts)
    
    def build_as_dict(self) -> Dict[str, Any]:
        """Build as structured dictionary for API calls"""
        return {
            "main_subject": self._main_subject,
            "camera_perspective": self._camera,
            "spatial_layout": self._spatial,
            "materials": self._materials,
            "lighting": self._lighting,
            "atmospheric": self._atmospheric,
            "colors": self._colors,
            "human_subjects": self._human_subjects,
            "scale": self._scale,
            "exclusions": self._exclusions,
            "production_quality": self._production_quality
        }


def enhance_existing_prompt(basic_prompt: str, enhancements: Dict[str, Any]) -> str:
    """
    Enhance an existing basic prompt with technical specifications
    
    Args:
        basic_prompt: The original prompt text
        enhancements: Dictionary with enhancement specifications
        
    Returns:
        str: Enhanced prompt with technical details
        
    Example:
        basic_prompt = "Modern gym with city view"
        enhancements = {
            "camera": "front-on view",
            "lighting": "sunlight streaming through glass with soft shadows",
            "materials": ["glossy chrome", "dark rubber flooring"],
            "atmospheric": "airy and spacious",
            "exclusions": ["NO people", "NO text"]
        }
    """
    enhanced_parts = [basic_prompt]
    
    if "camera" in enhancements:
        enhanced_parts.append(f"Camera: {enhancements['camera']}.")
    
    if "spatial_layout" in enhancements:
        layout = enhancements["spatial_layout"]
        if isinstance(layout, dict):
            enhanced_parts.append(
                f"Foreground: {layout.get('foreground', '')}. "
                f"Mid-ground: {layout.get('midground', '')}. "
                f"Background: {layout.get('background', '')}."
            )
    
    if "materials" in enhancements:
        materials = enhancements["materials"]
        if isinstance(materials, list):
            enhanced_parts.append(f"Materials: {', '.join(materials)}.")
        else:
            enhanced_parts.append(f"Materials: {materials}.")
    
    if "lighting" in enhancements:
        enhanced_parts.append(f"Lighting: {enhancements['lighting']}.")
    
    if "atmospheric" in enhancements:
        enhanced_parts.append(f"Atmospheric: {enhancements['atmospheric']}.")
    
    if "exclusions" in enhancements:
        exclusions = enhancements["exclusions"]
        if isinstance(exclusions, list):
            enhanced_parts.append(f"Exclusions: {', '.join(exclusions)}.")
        else:
            enhanced_parts.append(f"Exclusions: {exclusions}.")
    
    # Always add production quality
    enhanced_parts.append(
        "Production Quality: Photorealistic, cinematic composition, ultra-realistic textures, "
        "4k render quality, highly detailed."
    )
    
    return " ".join(enhanced_parts)


def create_gym_scene_prompt() -> str:
    """Example: Create enhanced gym scene prompt"""
    builder = EnhancedPromptBuilder()
    
    prompt = (builder
        .set_main_subject("Modern premium gym interior, clean and minimal layout")
        .set_camera("front-on view", "standard lens", "from inside looking out toward glass wall")
        .set_spatial_layout(
            foreground="2-3 sleek treadmills and 1 cable machine — slightly smaller in size — on glossy dark rubber flooring",
            midground="Open airy gym space with high-end chrome equipment",
            background="Large floor-to-ceiling glass wall with clear view of modern city skyline under bright blue daytime sky"
        )
        .add_materials(
            "glossy chrome metal equipment",
            "brushed steel accents",
            "premium dark rubber flooring with glossy finish",
            "smooth crystal-clear glass wall"
        )
        .set_lighting(
            direction="bright natural sunlight streaming through the glass",
            quality="soft and bright",
            effects=["realistic reflections on chrome and rubber surfaces", "soft shadows on floor", "subtle sunlight glow"]
        )
        .set_atmospheric(
            air_quality="clear air",
            ambiance="airy and spacious, premium professional atmosphere",
            weather="bright blue daytime sky"
        )
        .set_coral_accent("small coral-red towel draped on treadmill handlebar")
        .add_scale_modifiers("2-3 treadmills slightly smaller", "large floor-to-ceiling glass")
        .add_exclusions("NO people", "NO text", "NO branding", "NO angled perspective", "NO clutter")
        .add_production_quality("realistic reflections and soft shadows", "high-resolution")
        .build()
    )
    
    return prompt


def create_pov_phone_prompt() -> str:
    """Example: Create POV hand with phone prompt"""
    builder = EnhancedPromptBuilder()
    
    prompt = (builder
        .set_main_subject("POV close-up of a hand holding a smartphone")
        .set_camera("close-up", "standard lens", "POV from behind subject")
        .set_spatial_layout(
            foreground="Hand naturally gripping smartphone, phone screen visible showing financial app",
            midground="Phone centered in frame",
            background="Plain white background, isolated"
        )
        .add_human_subject(
            appearance="African American male, dark skin tone",
            clothing="long-sleeve jacket in #2C3E50 (dark charcoal), matte texture",
            action="holding smartphone with natural grip"
        )
        .add_materials(
            "matte fabric jacket with realistic wrinkles",
            "smooth glass phone screen with subtle reflections",
            "natural skin texture ultra-realistic"
        )
        .set_lighting(
            direction="soft natural lighting from front-left",
            quality="soft studio-quality",
            effects=["gentle shadows on hand", "no harsh contrasts"]
        )
        .set_atmospheric(
            ambiance="clean professional minimalist aesthetic"
        )
        .set_coral_accent("small coral-red notification badge on phone screen")
        .add_exclusions("NO busy backgrounds", "NO other objects", "NO accessories", "NO angled views")
        .add_production_quality(
            "ultra-realistic skin and fabric textures",
            "sharp focus on hand and phone",
            "professional product photography aesthetic"
        )
        .build()
    )
    
    return prompt


# Example usage functions
def example_usage():
    """Demonstrate how to use the enhanced prompt builder"""
    
    print("="*80)
    print("EXAMPLE 1: Gym Scene with Enhanced Specifications")
    print("="*80)
    print(create_gym_scene_prompt())
    print("\n")
    
    print("="*80)
    print("EXAMPLE 2: POV Phone with Enhanced Specifications")
    print("="*80)
    print(create_pov_phone_prompt())
    print("\n")
    
    print("="*80)
    print("EXAMPLE 3: Enhancing Existing Basic Prompt")
    print("="*80)
    basic = "Modern kitchen with chef preparing food"
    enhanced = enhance_existing_prompt(basic, {
        "camera": "close-up, front-on view",
        "lighting": "natural window light from left, soft shadows",
        "materials": ["polished wood cutting board", "glossy steel knife", "fresh vegetables"],
        "atmospheric": "warm professional kitchen ambiance",
        "exclusions": ["NO text", "NO clutter"]
    })
    print(f"Basic: {basic}\n")
    print(f"Enhanced: {enhanced}")


if __name__ == "__main__":
    example_usage()

