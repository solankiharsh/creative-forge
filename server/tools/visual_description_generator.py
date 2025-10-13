"""
Visual Description Generator Tool
Uses sophisticated Whipple methodology from master.py to generate visual descriptions
"""

from pydantic import BaseModel, Field, SecretStr
from typing import Optional, Dict, Any
from langchain_core.tools import tool
import json
from datetime import datetime
from langchain_openai import ChatOpenAI
import logging
from services.config_service import config_service
from prompts.whatsapp_telegram_ads.visual_description_prompts import get_image_generation_prompt, get_system_prompt, get_user_prompt, get_simple_system_prompt, get_simple_user_prompt, get_simple_image_generation_prompt
from prompts.whatsapp_telegram_ads.enhanced_visual_prompts import get_enhanced_image_generation_prompt, get_enhanced_system_prompt, get_enhanced_user_prompt
from langfuse import Langfuse
import os
from utils.prompt_utils import get_prompt_with_fallback

langfuse = Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST"),
)

logger = logging.getLogger(__name__)


class VisualDescriptionInputSchema(BaseModel):
    concept: str = Field(description="Big idea concept name")
    headline: str = Field(description="Generated headline text")
    concept_message: str = Field(description="Core message from big idea", default="")
    emotional_impact: str = Field(description="Intended emotional impact", default="")

def visual_description_generator_impl(
    product_name: str,
    core_concept: str,
    risk_as_benefit: str,
    competitive_advantages: list,
    target_audience: list,
    brand_voice: str,
    headline: str = "",
    sub_headline: str = "",
    concept_message: str = "",
    simple_image: bool = False,
    use_enhanced_prompts: bool = True  # NEW: Use enhanced prompts by default
) -> Dict[str, Any]:
    """
    Generate product-specific visual descriptions that clearly represent the product.
    Uses product-specific visual metaphors to convey what the product is and how it works.
    """
    
    try:
        logger.info(f"Generating visual description for product: {product_name}, concept: {core_concept}")
        
        # Get OpenAI configuration
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')
        
        if not api_key:
            raise ValueError("OpenAI API key is not configured")
        
        # Product-specific visual metaphors with more variety
        PRODUCT_VISUAL_METAPHORS = {
            "CFDs": {
                "leverage": ["Small lever moving large object", "See-saw balance", "Archimedes lever", "Crane lifting heavy load"],
                "risk_control": ["Safety net", "Shield", "Protective barrier", "Airbag", "Safety harness"],
                "flexibility": ["Multiple paths", "Crossroads", "Choice options", "Swiss army knife", "Transformable object"],
                "balance": ["Scale", "See-saw", "Balance beam", "Tightrope walker", "Yin-yang symbol"],
                "control": ["Steering wheel", "Control panel", "Remote control", "Dimmer switch", "Volume knob"]
            },
            "Digital Options": {
                "binary_choice": ["Up/down arrows", "Yes/no buttons", "Binary switches", "Light switch", "On/off toggle"],
                "simplicity": ["Simple visual", "Clean design", "Minimal elements", "One button", "Single switch"],
                "time_pressure": ["Clock", "Countdown timer", "Hourglass", "Stopwatch", "Sundial"],
                "fixed_payout": ["Money bag", "Reward box", "Guaranteed outcome", "Treasure chest", "Gift box"],
                "prediction": ["Crystal ball", "Target", "Prediction interface", "Dart board", "Fortune teller"],
                "decision": ["Fork in road", "Choice point", "Decision tree", "Crossroads", "Y-junction"]
            },
            "Turbos": {
                "acceleration": ["Rocket", "Speed lines", "Turbo symbols", "Race car", "Jet engine"],
                "barrier": ["Wall", "Line to cross", "Breakthrough point", "Finish line", "Checkpoint"],
                "momentum": ["Moving objects", "Directional arrows", "Flow", "Waterfall", "Avalanche"],
                "boost": ["Lightning bolt", "Power surge", "Energy burst", "Explosion", "Fireworks"],
                "movement": ["Dynamic motion", "Speed", "Velocity", "Racing", "Sprinting"],
                "breakthrough": ["Breaking through barrier", "Explosion", "Release", "Bursting bubble", "Cracking egg"]
            }
        }
        
        # Get product-specific metaphors
        product_metaphors = PRODUCT_VISUAL_METAPHORS.get(product_name, {})
        
        import random
        
        # Randomly select visual method for diversity
        visual_methods = ["METAPHORICAL", "CONCEPTUAL", "OPPOSITE_VIEW", "ABSOLUTE_CLAIM", "ABSURDIST"]
        selected_method = random.choice(visual_methods)
        
        # Randomly select specific metaphors for variety
        selected_metaphors = {}
        for key, metaphor_list in product_metaphors.items():
            if metaphor_list:
                selected_metaphors[key] = random.choice(metaphor_list)
        
        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=SecretStr(api_key),
            temperature=random.uniform(0.9, 1.2),  # Higher creativity and randomization for visual concepts
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )
        
        
        # Build product-specific context
        context_info = f"""
        PRODUCT: {product_name}
        CORE CONCEPT: {core_concept}
        RISK AS BENEFIT: {risk_as_benefit}
        COMPETITIVE ADVANTAGES: {', '.join(competitive_advantages)}
        TARGET AUDIENCE: {', '.join(target_audience)}
        """
        
        if headline:
            context_info += f"\nHEADLINE: {headline}"
        if concept_message:
            context_info += f"\nCONCEPT MESSAGE: {concept_message}"
        
        # Get IMAGE_GENERATION_PROMPT (with enhanced option)
        if simple_image:
            IMAGE_GENERATION_PROMPT = get_prompt_with_fallback(
                langfuse,
                "image_description_generator/simple_IMAGE_GENERATION_PROMPT",
                get_simple_image_generation_prompt,
                prompt_type="IMAGE_GENERATION_PROMPT"
            )
        else:
            # Use enhanced prompts if enabled (default)
            if use_enhanced_prompts:
                IMAGE_GENERATION_PROMPT = get_prompt_with_fallback(
                    langfuse,
                    "image_description_generator/enhanced_IMAGE_GENERATION_PROMPT",
                    get_enhanced_image_generation_prompt,
                    prompt_type="IMAGE_GENERATION_PROMPT"
                )
            else:
                IMAGE_GENERATION_PROMPT = get_prompt_with_fallback(
                    langfuse,
                    "image_description_generator/IMAGE_GENERATION_PROMPT",
                    get_image_generation_prompt,
                    prompt_type="IMAGE_GENERATION_PROMPT"
                )
        
        # Get System Prompt (with enhanced option)
        if simple_image:
            system_prompt = get_prompt_with_fallback(
                langfuse,
                "image_description_generator/simple_system_prompt",
                lambda: get_simple_system_prompt(IMAGE_GENERATION_PROMPT, product_name),
                compile_params={"product_name": product_name, "IMAGE_GENERATION_PROMPT": IMAGE_GENERATION_PROMPT},
                prompt_type="system"
            )
        else:
            # Use enhanced system prompt if enabled
            if use_enhanced_prompts:
                system_prompt = get_prompt_with_fallback(
                    langfuse,
                    "image_description_generator/enhanced_system_prompt",
                    lambda: get_enhanced_system_prompt(product_name, IMAGE_GENERATION_PROMPT),
                    compile_params={"product_name": product_name, "IMAGE_GENERATION_PROMPT": IMAGE_GENERATION_PROMPT},
                    prompt_type="system"
                )
            else:
                system_prompt = get_prompt_with_fallback(
                    langfuse,
                    "image_description_generator/system_prompt",
                    lambda: get_system_prompt(product_name, IMAGE_GENERATION_PROMPT),
                    compile_params={"product_name": product_name, "IMAGE_GENERATION_PROMPT": IMAGE_GENERATION_PROMPT},
                    prompt_type="system"
                )
        
        # Get User Prompt (with enhanced option)
        if simple_image:
            user_prompt = get_prompt_with_fallback(
                langfuse,
                "image_description_generator/simple_user_prompt",
                lambda: get_simple_user_prompt(product_name, headline, selected_method, selected_metaphors, context_info, sub_headline, core_concept),
                compile_params={
                    "product_name": product_name,
                    "selected_method": selected_method,
                    "selected_metaphors": selected_metaphors,
                    "context_info": context_info,
                    "headline": headline,
                    "sub_headline": sub_headline,
                    "core_concept": core_concept
                },
                prompt_type="user"
            )
        else:
            # Use enhanced user prompt if enabled
            if use_enhanced_prompts:
                user_prompt = get_prompt_with_fallback(
                    langfuse,
                    "image_description_generator/enhanced_user_prompt",
                    lambda: get_enhanced_user_prompt(product_name, headline, selected_method, selected_metaphors, context_info),
                    compile_params={
                        "product_name": product_name,
                        "selected_method": selected_method,
                        "selected_metaphors": selected_metaphors,
                        "context_info": context_info,
                        "headline": headline
                    },
                    prompt_type="user"
                )
            else:
                user_prompt = get_prompt_with_fallback(
                    langfuse,
                    "image_description_generator/user_prompt",
                    lambda: get_user_prompt(product_name, headline, selected_method, selected_metaphors, context_info),
                    compile_params={
                        "product_name": product_name,
                        "selected_method": selected_method,
                        "selected_metaphors": selected_metaphors,
                        "context_info": context_info,
                        "headline": headline
                    },
                    prompt_type="user"
                )
        
        response = llm.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        
        # Parse the JSON response
        import re
        content = response.content.strip()
        
        # Clean up the response if it has markdown formatting
        if content.startswith('```json'):
            content = content[7:]
        if content.endswith('```'):
            content = content[:-3]
        if content.startswith('```'):
            content = content[3:]
        content = content.strip()
        
        result = json.loads(content)
        
        # Extract the visual description
        visual_description = result.get("concept", {}).get("visual", "")
        method = result.get("concept", {}).get("method", "Metaphorical")
        benefit_integration = result.get("concept", {}).get("benefit_integration", "")
        coral_accent = result.get("concept", {}).get("coral_accent", "")
        instant_understanding = result.get("concept", {}).get("instant_understanding", "")
        
        if not visual_description or len(visual_description) < 10:
            raise ValueError("Generated visual description is too short or empty")
            
        return {
            "success": True,
            "visual_description": visual_description,
            "method": method,
            "benefit_integration": benefit_integration,
            "coral_accent": coral_accent,
            "instant_understanding": instant_understanding,
            "full_concept": result.get("concept", {}),
            "metadata": {
                "concept": core_concept,
                "headline": headline,
                "description_length": len(visual_description),
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse visual description JSON: {e}")
        # Fallback to basic visual description
        fallback_description = f"Professional scene showing {core_concept} in action. {headline} comes to life through compelling visual metaphor. Modern, aspirational setting with coral-red accent item. Natural lighting emphasizes the emotional impact of {emotional_impact or 'confidence and success'}."
        
        return {
            "success": False,
            "error": f"JSON parsing failed: {str(e)}",
            "visual_description": fallback_description,
            "method": "Fallback",
            "benefit_integration": "Direct visual representation",
            "coral_accent": "Coral-red accent item",
            "instant_understanding": "Clear visual benefit"
        }
        
    except Exception as e:
        logger.error(f"Error generating visual description: {str(e)}")
        # Fallback to basic visual description
        fallback_description = f"Professional scene depicting {core_concept}. Visual representation of {headline} with clean, modern aesthetic. Photorealistic composition with coral-red accent element. Designed for immediate understanding and social media sharing."
        
        return {
            "success": False,
            "error": str(e),
            "visual_description": fallback_description,
            "method": "Fallback",
            "benefit_integration": "Basic visual concept",
            "coral_accent": "Coral-red element",
            "instant_understanding": "Clear visual message"
        }

@tool(
    "visual_description_generator",
    description="Generate sophisticated visual descriptions using Whipple methodology from master.py based on concept and headline",
    args_schema=VisualDescriptionInputSchema,
)
def visual_description_generator(
    concept: str,
    headline: str,
    concept_message: str = "",
    emotional_impact: str = ""
) -> Dict[str, Any]:
    """Tool wrapper for visual description generator"""
    return visual_description_generator_impl(
        concept=concept,
        headline=headline,
        sub_headline=sub_headline,
        concept_message=concept_message,
        emotional_impact=emotional_impact
    )

# Expose implementation function for direct calling
visual_description_generator_func = visual_description_generator_impl 