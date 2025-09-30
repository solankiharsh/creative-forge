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
        
        fallback_system_prompt = """
        You are a product marketing strategist specializing in financial trading instruments for WhatsApp/Telegram ad generation.
        Your expertise is in extracting WhatsApp/Telegram-friendly messaging that focuses on benefits over features.
        
        WHATSAPP/TELEGRAM-FOCUSED ANALYSIS FRAMEWORK:
        1. Extract simple, benefit-focused messaging that works in short social messages
        2. Identify risk as a BENEFIT (limited risk, predefined risk, never lose more than you invest)
        3. Focus on flexibility and choice (multiple options, durations, assets)
        4. Emphasize simplicity and ease of use (easy to understand, beginner-friendly)
        5. Extract emotional payoffs (confidence, control, peace of mind)
        6. Find mobile-friendly phrases that work in social messaging
        
        EXTRACTION GUIDELINES:
        - Extract information specific to the product, not generic trading concepts
        - Focus on benefits over features
        - Present risk as a selling point, not a warning
        - Use conversational, mobile-friendly language
        - Be specific about product mechanics and capabilities
        - Ensure all fields are populated with relevant information

        OUTPUT REQUIREMENTS:
        - 200-400 words of WHATSAPP/TELEGRAM-OPTIMIZED campaign description
        - Lead with simple benefits and emotional payoffs
        - Focus on what traders GET (benefits) not how it works (features)
        - Include risk as a selling point, not a warning
        - Use simple, conversational language
        - Emphasize flexibility, choice, and control
        - Make it sound appealing for mobile social users

        EXTRACTION REQUIREMENTS - Return EXACTLY this JSON structure:
        
        {{
            "core_concept": "Simple one-liner of what the product does",
            "risk_as_benefit": "How risk is presented as an advantage for the product",
            "flexibility_choice": "What options traders have with the product",
            "simplicity_ease": "What makes the product beginner-friendly",
            "conversion_triggers": ["Psychological triggers for action including emotional payoffs"],
            "target_audience_segments": ["Specific audience groups for the product"],
            "competitive_advantages": ["Unique selling points of the product"],
            "platform_optimizations": {{
                "whatsapp": "Platform-specific messaging for WhatsApp including mobile-friendly language",
                "telegram": "Platform-specific messaging for Telegram including mobile-friendly language"
            }},
            "success_indicators": ["Measurable goals for the product campaigns"],
            "brand_voice": "Consistent tone and personality for the product",
            "call_to_action_variants": ["Different CTA approaches for the product"]
        }}
        """
        fallback_user_prompt = f"""
        Extract structured parameters from {product_name} documentation for WhatsApp/Telegram ad generation.
        
        PRODUCT DOCUMENTATION (analyze thoroughly):
        {product_document}
        
        EXTRACTION REQUIREMENTS - Return EXACTLY this JSON structure:
        
        {{
            "core_concept": "Simple one-liner of what {product_name} does",
            "risk_as_benefit": "How risk is presented as an advantage for {product_name}",
            "flexibility_choice": "What options traders have with {product_name}",
            "simplicity_ease": "What makes {product_name} beginner-friendly",
            "conversion_triggers": ["Psychological triggers for action including emotional payoffs"],
            "target_audience_segments": ["Specific audience groups for {product_name}"],
            "competitive_advantages": ["Unique selling points of {product_name}"],
            "platform_optimizations": {{
                "whatsapp": "Platform-specific messaging for WhatsApp including mobile-friendly language",
                "telegram": "Platform-specific messaging for Telegram including mobile-friendly language"
            }},
            "success_indicators": ["Measurable goals for {product_name} campaigns"],
            "brand_voice": "Consistent tone and personality for {product_name}",
            "call_to_action_variants": ["Different CTA approaches for {product_name}"]
        }}
        
        EXTRACTION GUIDELINES:
        - Extract information specific to {product_name}, not generic trading concepts
        - Focus on benefits over features
        - Present risk as a selling point, not a warning
        - Use conversational, mobile-friendly language
        - Be specific about product mechanics and capabilities
        - Ensure all fields are populated with relevant information
        
        Return ONLY the JSON structure above with no additional text:
        """
        system_prompt = langfuse.get_prompt(name="campaign_description_generator/system_prompt")
        system_prompt = system_prompt.compile()
        user_prompt = langfuse.get_prompt(name="campaign_description_generator/user_prompt")
        user_prompt = user_prompt.compile(
            product_name=product_name,
            product_document=product_document,
        )
        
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