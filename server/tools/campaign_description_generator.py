"""
Campaign Description Generator Tool
AI-powered campaign description generation based on product documents
"""

from pydantic import BaseModel, Field, SecretStr
from typing import Optional, Dict, Any
from langchain_core.tools import tool
import json
from datetime import datetime
from langchain_openai import ChatOpenAI
import logging
from services.config_service import config_service
from prompts.whatsapp_telegram_ads.campaign_description_prompts import get_system_prompt, get_user_prompt
from langfuse import Langfuse
import os
langfuse = Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST"),
)

logger = logging.getLogger(__name__)

class CampaignDescriptionInputSchema(BaseModel):
    product_name: str = Field(description="Product name (CFDs, Digital Options, Turbos)")
    product_document: str = Field(description="Product documentation content")
    target_platform: str = Field(description="Target platform for the campaign", default="WhatsApp/Telegram")
    campaign_goal: str = Field(description="Primary campaign goal", default="user acquisition and engagement")

def campaign_description_generator_impl(
    product_name: str,
    product_document: str,
    target_platform: str = "WhatsApp/Telegram",
    campaign_goal: str = "user acquisition and engagement"
) -> Dict[str, Any]:
    """
    Generate AI-powered campaign descriptions based on product documentation.
    This creates strategic campaign briefs that will be fed into the big ideas generator.
    """
    
    try:
        logger.info(f"Generating campaign description for {product_name}")
        
        # Get OpenAI configuration
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')
        
        if not api_key:
            raise ValueError("OpenAI API key is not configured")
            
        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=SecretStr(api_key),
            temperature=0.6,  # Creative but focused
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )
        
        # Get System Prompt
        try:
            system_prompt = langfuse.get_prompt(name="campaign_description_generator/system_prompt")
            system_prompt = system_prompt.compile()
            logger.info(f"Using system prompt from langfuse")
        except Exception as e:
            logger.error(f"Fallback, Error compiling system prompt: {e}")
            system_prompt = get_system_prompt()
            logger.info(f"Using fallback system prompt: {system_prompt[:20]}")

        # Get User Prompt
        try:
            user_prompt = langfuse.get_prompt(name="campaign_description_generator/user_prompt")
            user_prompt = user_prompt.compile(
                product_name=product_name,
                product_document=product_document,
            )
        except Exception as e:
            logger.error(f"Fallback, Error compiling user prompt: {e}")
            user_prompt = get_user_prompt(product_name, product_document)
            logger.info(f"Using fallback user prompt: {user_prompt[:20]}")
        
        response = llm.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        
        # Parse JSON response
        content = response.content.strip()
        
        # Clean up the response if it has markdown formatting
        if content.startswith('```json'):
            content = content[7:]
        if content.endswith('```'):
            content = content[:-3]
        if content.startswith('```'):
            content = content[3:]
        content = content.strip()
        
        try:
            import json
            extracted_params = json.loads(content)
            
            # Validate required fields
            required_fields = [
                "core_concept", "risk_as_benefit", "flexibility_choice", 
                "simplicity_ease", "conversion_triggers", "target_audience_segments",
                "competitive_advantages", "platform_optimizations", "success_indicators",
                "brand_voice", "call_to_action_variants"
            ]
            
            for field in required_fields:
                if field not in extracted_params:
                    raise ValueError(f"Missing required field: {field}")
            
            return {
                "success": True,
                "extracted_parameters": extracted_params,
                "metadata": {
                    "product_name": product_name,
                    "target_platform": target_platform,
                    "campaign_goal": campaign_goal,
                    "extraction_timestamp": datetime.now().isoformat()
                }
            }
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON response from LLM: {e}")
        except Exception as e:
            logger.error(f"Error generating campaign description: {str(e)}")
            raise ValueError(f"Failed to generate campaign description for {product_name}: {str(e)}")
    except Exception as e:
        logger.error(f"Error in campaign description generator: {str(e)}")
        raise ValueError(f"Campaign description generator failed for {product_name}: {str(e)}")

def campaign_description_generator_func(
    product_name: str,
    product_document: str,
    target_platform: str = "WhatsApp/Telegram",
    campaign_goal: str = "user acquisition and engagement"
) -> Dict[str, Any]:
    """
    Wrapper function for campaign_description_generator_impl
    """
    return campaign_description_generator_impl(
        product_name=product_name,
        product_document=product_document,
        target_platform=target_platform,
        campaign_goal=campaign_goal
    )

@tool(
    "campaign_description_generator",
    description="Generate AI-powered campaign descriptions based on product documentation for big ideas generation",
    args_schema=CampaignDescriptionInputSchema,
)
def campaign_description_generator(
    product_name: str,
    product_document: str,
    target_platform: str = "WhatsApp/Telegram",
    campaign_goal: str = "user acquisition and engagement"
) -> Dict[str, Any]:
    """Tool wrapper for campaign description generator"""
    return campaign_description_generator_impl(
        product_name=product_name,
        product_document=product_document,
        target_platform=target_platform,
        campaign_goal=campaign_goal
    )

# Expose implementation function for direct calling
campaign_description_generator_func = campaign_description_generator_impl 