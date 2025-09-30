"""
Copy Text Generator Tool
Sophisticated copy generation using advanced prompting methodology from advanced_headline_generator.py
Generates compelling WhatsApp/Telegram copy based on headlines, campaign context, and platform information
"""

from pydantic import BaseModel, Field, SecretStr
from typing import Optional, Dict, Any, List
from langchain_core.tools import tool
import json
from datetime import datetime
from langchain_openai import ChatOpenAI
import logging
from services.config_service import config_service
from prompts.whatsapp_telegram_ads.copy_text_prompts import get_system_prompt, get_user_prompt
from langfuse import Langfuse
import os
import re

langfuse = Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST"),
)

logger = logging.getLogger(__name__)

# Copy Generation Principles from advanced_headline_generator.py
PSYCHOLOGICAL_TECHNIQUES = {
    "loss_aversion": {
        "name": "Loss Aversion",
        "description": "People are more motivated to avoid losses than to achieve equivalent gains",
        "copy_approach": "Emphasize what users risk losing by not taking action",
        "power_words": ["lose", "risk", "miss", "avoid", "protect", "secure"]
    },
    "social_proof": {
        "name": "Social Proof", 
        "description": "Show that others are using or endorsing to make it seem popular and trustworthy",
        "copy_approach": "Highlight community, user numbers, testimonials, and popularity",
        "power_words": ["join", "millions", "users", "community", "popular", "trusted"]
    },
    "scarcity": {
        "name": "Scarcity",
        "description": "Highlight limited availability or time to create urgency and drive action",
        "copy_approach": "Create sense of exclusivity and limited opportunity",
        "power_words": ["limited", "exclusive", "only", "few", "rare", "select"]
    },
    "authority": {
        "name": "Authority",
        "description": "People defer to experts and figures of authority",
        "copy_approach": "Reference expertise, credentials, industry leadership",
        "power_words": ["expert", "professional", "trusted", "proven", "certified", "awarded"]
    },
    "reciprocity": {
        "name": "Reciprocity",
        "description": "People feel obligated to return favors or kindness",
        "copy_approach": "Offer value first, create sense of mutual benefit",
        "power_words": ["free", "gift", "bonus", "complimentary", "reward", "benefit"]
    },
    "curiosity": {
        "name": "Curiosity",
        "description": "Create intrigue and desire to learn more",
        "copy_approach": "Tease exclusive information, hint at insider knowledge",
        "power_words": ["secret", "hidden", "discover", "reveal", "mystery", "exclusive"]
    },
    "FOMO": {
        "name": "Fear of Missing Out",
        "description": "The anxiety that others might be having rewarding experiences",
        "copy_approach": "Show what others are achieving, emphasize timing",
        "power_words": ["don't miss", "everyone's", "trending", "happening", "now", "opportunity"]
    },
    "urgency": {
        "name": "Urgency",
        "description": "Create time pressure for immediate action",
        "copy_approach": "Emphasize time-sensitive opportunities and immediate benefits",
        "power_words": ["now", "fast", "quickly", "immediate", "urgent", "today"]
    },
    "altercasting": {
        "name": "Altercasting",
        "description": "Position user as already being a certain type of person",
        "copy_approach": "Speak to their identity as successful, smart, forward-thinking",
        "power_words": ["you're", "successful", "smart", "savvy", "belongs", "deserves"]
    }
}

BRAND_TONES = {
    "professional": {
        "name": "Professional",
        "description": "Clean, reliable business communication",
        "copy_style": "Informative, trustworthy, factual with confident authority",
        "voice_characteristics": ["credible", "sophisticated", "clear", "respectful"]
    },
    "casual_friendly": {
        "name": "Casual & Friendly",
        "description": "Approachable, warm communication that builds connection",
        "copy_style": "Conversational, warm, relatable with personal touch",
        "voice_characteristics": ["approachable", "human", "empathetic", "encouraging"]
    },
    "urgent_action": {
        "name": "Urgent & Action-Oriented",
        "description": "Direct, compelling communication focused on immediate action",
        "copy_style": "Bold, direct, action-focused with clear urgency",
        "voice_characteristics": ["commanding", "decisive", "energetic", "compelling"]
    },
    "expert_authoritative": {
        "name": "Expert & Authoritative",
        "description": "Data-driven expertise with sophisticated psychological triggers",
        "copy_style": "Authoritative expertise with sophisticated insights",
        "voice_characteristics": ["knowledgeable", "confident", "insightful", "sophisticated"]
    }
}

WHATSAPP_COPY_STRUCTURE = {
    "sub_headline": {
        "purpose": "Expand and support the main headline",
        "length": "7-15 tokens",
        "style": "Explanatory, benefit-focused, creates anticipation"
    },
    "copy_body": {
        "purpose": "Main persuasive content with emotional connection",
        "length": "10-15 tokens",
        "style": "Conversational, benefit-driven, includes social proof and call-to-action"
    },
    "whatsapp_optimization": {
        "emoji_usage": "Strategic placement for emphasis and emotion",
        "paragraph_breaks": "Short paragraphs for mobile readability",
        "call_to_action": "Clear, specific, action-oriented closing"
    }
}

class CopyTextInputSchema(BaseModel):
    headline: str = Field(description="The generated headline text")
    campaign_description: str = Field(description="AI-generated campaign description")
    platform_context: List[Dict[str, Any]] = Field(description="Platform context summaries", default=[])
    psychological_trigger: str = Field(description="Primary psychological trigger to use")
    brand_tone: str = Field(description="Brand tone: professional, casual_friendly, urgent_action, expert_authoritative", default="professional")
    primary_objective: str = Field(description="Primary objective: brand_awareness, lead_generation, drive_sales, engagement", default="drive_sales")

def copy_text_generator_impl(
    product_name: str,
    headline: str,
    extracted_params: dict,
    platform_context: List[Dict[str, Any]] = None,
    psychological_trigger: str = "social_proof"
) -> Dict[str, Any]:
    """
    Generate sophisticated WhatsApp/Telegram copy using advanced prompting methodology.
    Takes headline, campaign context, and platform information to create compelling copy.
    """
    
    try:
        logger.info(f"Generating copy for headline: {headline}")
        
        # Get OpenAI configuration
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')
        
        if not api_key:
            raise ValueError("OpenAI API key is not configured")
            
        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=SecretStr(api_key),
            temperature=0.7,  # Creative but controlled for copy generation
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )
        
        # Prepare platform context
        platform_context_text = ""
        if platform_context:
            platform_context_text = "\n\nPLATFORM CONTEXT:\n"
            for ctx in platform_context:
                platform_name = ctx.get('platform_name', 'Platform')
                relevant_content = ctx.get('relevant_content', '')
                key_features = ctx.get('key_features', [])
                platform_context_text += f"- {platform_name}: {relevant_content}\n"
                if key_features:
                    platform_context_text += f"  Key Features: {', '.join(key_features)}\n"
        
        # Get technique and tone configurations
        technique = PSYCHOLOGICAL_TECHNIQUES.get(psychological_trigger, PSYCHOLOGICAL_TECHNIQUES["social_proof"])
        tone = BRAND_TONES["professional"]  # Fixed value
    

        # Get System Prompt
        try:
            # Try to use the system prompt from langfuse
            system_prompt = langfuse.get_prompt(name="copy_text_generator/system_prompt")
            system_prompt = system_prompt.compile(
                technique_name=technique['name'],
                technique_description=technique['description'],
                technique_copy_approach=technique['copy_approach'],
                technique_power_words=', '.join(technique['power_words']),
                tone_name=tone['name'],
                tone_description=tone['description'],
                tone_copy_style=tone['copy_style'],
                tone_voice_characteristics=', '.join(tone['voice_characteristics']),
                WHATSAPP_COPY_STRUCTURE_sub_headline_length=WHATSAPP_COPY_STRUCTURE['sub_headline']['length'],
                WHATSAPP_COPY_STRUCTURE_sub_headline_style=WHATSAPP_COPY_STRUCTURE['sub_headline']['style'],
                WHATSAPP_COPY_STRUCTURE_copy_body_length=WHATSAPP_COPY_STRUCTURE['copy_body']['length'],
                WHATSAPP_COPY_STRUCTURE_copy_body_style=WHATSAPP_COPY_STRUCTURE['copy_body']['style'],
            )
            logger.info(f"Using system prompt from langfuse")
        except Exception as e:
            # Fallback to basic system prompts
            system_prompt = get_system_prompt(technique, tone, WHATSAPP_COPY_STRUCTURE)
            logger.error(f"Error compiling system prompt: {e}")
            logger.info(f"Using fallback system prompt: {system_prompt[:20]}")

        # Get User Prompt
        try:
            user_prompt = langfuse.get_prompt(name="copy_text_generator/user_prompt")
            user_prompt = user_prompt.compile(
                headline=headline,
                extracted_params_product_name=extracted_params.get('product_name', 'Trading Product'),
                extracted_params_core_concept=extracted_params['core_concept'],
                extracted_params_risk_as_benefit=extracted_params['risk_as_benefit'],
                extracted_params_competitive_advantages=', '.join(extracted_params.get('competitive_advantages', [])),
                extracted_params_target_audience_segments=', '.join(extracted_params.get('target_audience_segments', [])),
                extracted_params_brand_voice=extracted_params.get('brand_voice', 'Professional'),
                platform_context_text=platform_context_text,
                technique_name=technique['name'],
                technique_copy_approach=technique['copy_approach'],
                technique_power_words=', '.join(technique['power_words']),
            )
        except Exception as e:
            user_prompt = get_user_prompt(headline, extracted_params, platform_context_text, technique)
            logger.error(f"Fallback, Error compiling user prompt: {e}")
            logger.info(f"Using fallback user prompt: {user_prompt[:20]}")

        # Invoke the LLM
        response = llm.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        
        # Parse the JSON response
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
        
        # Extract the copy elements
        sub_headline = result.get("sub_headline", "")
        copy_body = result.get("copy_body", "")
        psychological_elements = result.get("psychological_elements_used", "")
        tone_applied = result.get("tone_applied", "")
        
        if not sub_headline or not copy_body:
            raise ValueError("Generated copy is missing required elements")
            
        return {
            "success": True,
            "sub_headline": sub_headline,
            "copy_body": copy_body,
            "psychological_elements_used": psychological_elements,
            "tone_applied": tone_applied,
            "metadata": {
                "headline": headline,
                "psychological_trigger": psychological_trigger,
                "brand_tone": "professional",
                "primary_objective": "drive_sales",
                "sub_headline_length": len(sub_headline),
                "copy_body_length": len(copy_body),
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse copy text JSON: {e}")
        # Fallback to basic copy
        fallback_sub = f"Experience the power of {headline.lower()}"
        fallback_copy = f"🌟 Join thousands who've already discovered the difference. Ready to unlock your potential? Take the first step today and see what's possible."
        
        return {
            "success": False,
            "error": f"JSON parsing failed: {str(e)}",
            "sub_headline": fallback_sub,
            "copy_body": fallback_copy,
            "psychological_elements_used": "Fallback social proof approach",
            "tone_applied": "Basic professional tone"
        }
        
    except Exception as e:
        logger.error(f"Error generating copy text: {str(e)}")
        # Fallback to basic copy
        fallback_sub = f"Discover what {headline.lower()} can do"
        fallback_copy = f"💪 Ready to take control? Join a community of successful traders who've made the smart choice. Your journey starts with one click."
        
        return {
            "success": False,
            "error": str(e),
            "sub_headline": fallback_sub,
            "copy_body": fallback_copy,
            "psychological_elements_used": "Fallback approach",
            "tone_applied": "Basic tone"
        }

def replace_em_dashes(text):
    # Include em dash, en dash, and horizontal bar (but NOT regular hyphen)
    dash_pattern = r'[—–―—]'  # U+2014, U+2013, U+2015
    
    # 1. Replace dash before <a href with a comma ( , )
    text = re.sub(f'{dash_pattern}\s*(<a href)', r', \1', text)
    
    # 2. Replace dash before a letter
    def replacer(match):
        # match.group(1): the first character of the next word
        if match.group(1).isupper():
            return '. ' + match.group(1)
        else:
            return ', ' + match.group(1)
    
    pattern = f'{dash_pattern}\s*([A-Za-z])'
    text = re.sub(pattern, replacer, text)
    
    return text

def generate_copy(
    product_name: str,
    headline: str,
    extracted_params: dict,
    platform_context: List[Dict[str, Any]] = None,
    psychological_trigger: str = "social_proof"
) -> Dict[str, Any]:
    """Tool wrapper for copy text generator"""
    generated_copy = copy_text_generator_impl(
        product_name=product_name,
        headline=headline,
        extracted_params=extracted_params,
        platform_context=platform_context or [],
        psychological_trigger=psychological_trigger
    )

    #post process — em dashes
    generated_copy["sub_headline"] = replace_em_dashes(generated_copy["sub_headline"])
    generated_copy["copy_body"] = replace_em_dashes(generated_copy["copy_body"])
    generated_copy["psychological_elements_used"] = replace_em_dashes(generated_copy["psychological_elements_used"])
    return generated_copy

