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
        
        system_prompt = """
        You are a product marketing strategist specializing in financial trading instruments.
        Your expertise is in extracting and articulating the unique value propositions of specific trading products.
        
        PRODUCT-FOCUSED ANALYSIS FRAMEWORK:
        1. Deep-dive into specific product mechanics and capabilities
        2. Identify unique differentiators vs competitor products
        3. Extract specific use cases and trading scenarios
        4. Understand exact benefits this product delivers
        5. Connect product features to trader outcomes and success stories
        
        OUTPUT REQUIREMENTS:
        - 200-400 words of PRODUCT-SPECIFIC campaign description
        - Lead with product capabilities and unique mechanics
        - Focus on what THIS specific product does differently
        - Include specific trading scenarios and use cases
        - Connect product features directly to trader success
        - Maintain authoritative yet accessible tone
        """
        
        user_prompt = f"""
        Create a PRODUCT-FOCUSED campaign description for {product_name} targeting {target_platform} to achieve {campaign_goal}.
        
        PRODUCT DOCUMENTATION (analyze thoroughly):
        {product_document[:1500]}
        
        PRODUCT-FOCUSED ANALYSIS REQUIREMENTS:
        
        1. PRODUCT SPECIFICITY: What makes {product_name} unique?
           - Exact mechanics and how it works
           - Specific features and capabilities
           - Unique advantages over alternatives
           
        2. PRODUCT DIFFERENTIATION: Why choose {product_name}?
           - What can you do with {product_name} that you can't elsewhere?
           - Specific benefits and outcomes
           - Competitive advantages
           
        3. PRODUCT USE CASES: When and how traders use {product_name}?
           - Specific trading scenarios
           - Market conditions where it excels
           - Types of strategies it enables
           
        4. PRODUCT SUCCESS STORIES: What outcomes does {product_name} deliver?
           - Specific benefits traders achieve
           - Success metrics and results
           - Real-world applications
        
        5. PRODUCT POSITIONING: How should {product_name} be positioned?
           - Target trader profile
           - Emotional connection to product capabilities
           - Aspirational outcomes through product use
        
        CAMPAIGN FOUNDATION FOCUS:
        - Start with what {product_name} IS and DOES specifically
        - Explain WHY {product_name} matters for traders
        - Detail HOW {product_name} delivers results
        - Connect {product_name} features to trader ambitions
        - Position {product_name} as the ideal solution for specific needs
        
        Generate a campaign description that's grounded in {product_name}'s actual capabilities.
        Be specific about product mechanics, not generic about trading benefits.
        Focus on THIS product's story, not general trading narratives.
        
        Return ONLY the product-focused campaign description (no JSON, no quotes, no formatting):
        """
        
        response = llm.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        
        campaign_description = response.content.strip()
        
        # Validate the description
        if not campaign_description or len(campaign_description) < 100:
            raise ValueError("Generated campaign description is too short or empty")
            
        return {
            "success": True,
            "campaign_description": campaign_description,
            "metadata": {
                "product_name": product_name,
                "target_platform": target_platform,
                "campaign_goal": campaign_goal,
                "description_length": len(campaign_description),
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"Error generating campaign description: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "campaign_description": f"Strategic {target_platform} campaign for {product_name} focused on {campaign_goal}. Leveraging product capabilities to drive user acquisition through compelling social media engagement."
        }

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