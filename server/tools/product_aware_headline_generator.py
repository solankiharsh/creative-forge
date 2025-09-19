"""
Product-Aware Headline Generator Tool
Wraps the advanced headline generator to ensure product names are prominently featured in headlines
"""

from pydantic import BaseModel, Field, SecretStr
from typing import Dict, Any, List
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
import logging
import json
from tools.advanced_headline_generator import advanced_headline_generator_func
from services.config_service import config_service

logger = logging.getLogger(__name__)

class ProductAwareHeadlineInputSchema(BaseModel):
    product_name: str = Field(description="The specific product name that MUST be mentioned in headlines")
    campaign_description: str = Field(description="The campaign description or document content")
    primary_objective: str = Field(description="Primary objective: brand_awareness, lead_generation, or drive_sales", default="drive_sales")
    brand_tone: str = Field(description="Brand tone: professional, casual_friendly, or urgent_action", default="professional")
    use_tree_of_thoughts: bool = Field(description="Use Tree of Thoughts methodology for enhanced creativity", default=True)

def product_aware_headline_generator_impl(
    product_name: str,
    campaign_description: str,
    primary_objective: str = "drive_sales",
    brand_tone: str = "professional",
    use_tree_of_thoughts: bool = True
) -> Dict[str, Any]:
    """
    Generate headlines that explicitly mention the product name while using sophisticated Tree of Thoughts methodology.
    
    This tool ensures that the product name is prominently featured in the campaign description
    and validates that generated headlines actually mention the product.
    """
    
    try:
        logger.info(f"Starting product-aware headline generation for product: {product_name}")
        
        # Enhance the campaign description to prominently feature the product name
        enhanced_campaign_description = f"""
PRODUCT: {product_name}

CAMPAIGN FOCUS: This is a marketing campaign specifically for {product_name}.

CORE REQUIREMENT: All headlines MUST mention "{product_name}" explicitly.

CAMPAIGN DETAILS:
{campaign_description}

MANDATORY HEADLINE REQUIREMENT: Every headline generated must include the product name "{product_name}" to ensure brand recognition and product awareness. This is non-negotiable for this campaign.
"""
        
        # Call the existing advanced headline generator with enhanced description
        result = advanced_headline_generator_func(
            campaign_description=enhanced_campaign_description,
            primary_objective=primary_objective,
            brand_tone=brand_tone,
            use_tree_of_thoughts=use_tree_of_thoughts
        )
        
        if not result.get("success", False):
            logger.warning("Advanced headline generator failed, returning error")
            return result
        
        # Validate and filter headlines to ensure they mention the product name
        original_headlines = result.get("headlines", [])
        product_aware_headlines = []
        
        for headline in original_headlines:
            headline_text = headline.get("text", headline) if isinstance(headline, dict) else str(headline)
            
            # Check if product name is mentioned (case-insensitive)
            if product_name.lower() in headline_text.lower():
                product_aware_headlines.append(headline)
                logger.info(f"✓ Product-aware headline: {headline_text}")
            else:
                # Try to intelligently inject the product name using AI
                enhanced_headline = inject_product_name_with_ai(headline_text, product_name, campaign_description)
                if enhanced_headline:
                    if isinstance(headline, dict):
                        enhanced_headline_obj = headline.copy()
                        enhanced_headline_obj["text"] = enhanced_headline
                        enhanced_headline_obj["char_count"] = len(enhanced_headline)
                        enhanced_headline_obj["compliance"] = "enhanced_with_product"
                    else:
                        enhanced_headline_obj = {
                            "text": enhanced_headline,
                            "char_count": len(enhanced_headline),
                            "compliance": "enhanced_with_product"
                        }
                    product_aware_headlines.append(enhanced_headline_obj)
                    logger.info(f"✓ Enhanced headline: {enhanced_headline}")
                else:
                    logger.warning(f"✗ Skipping headline without product mention: {headline_text}")
        
        # If we don't have enough product-aware headlines, generate more specifically
        if len(product_aware_headlines) < 5:
            logger.info("Generating additional product-specific headlines...")
            additional_headlines = generate_explicit_product_headlines(
                product_name, campaign_description, primary_objective, brand_tone
            )
            product_aware_headlines.extend(additional_headlines)
        
        # Update the result
        result["headlines"] = product_aware_headlines[:10]  # Keep max 10
        result["product_name"] = product_name
        result["product_mentions"] = len(product_aware_headlines)
        result["methodology"] = f"{result.get('methodology', 'unknown')}_product_aware"
        
        logger.info(f"Generated {len(product_aware_headlines)} product-aware headlines for {product_name}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error in product-aware headline generator: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "headlines": [],
            "product_name": product_name,
            "methodology": "error"
        }

def inject_product_name_with_ai(headline_text: str, product_name: str, campaign_context: str = "") -> str:
    """
    Use AI to intelligently inject the product name into a headline while maintaining its appeal and meaning.
    Returns None if injection fails or would make headline too long.
    """
    
    try:
        # Get OpenAI configuration
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')
        
        if not api_key:
            logger.warning("OpenAI API key not configured, falling back to rule-based injection")
            return inject_product_name_fallback(headline_text, product_name)
        
        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=SecretStr(api_key),
            temperature=0.3,  # Low temperature for consistency
            base_url=openai_config.get('url'),
            max_tokens=100
        )
        
        prompt = f"""
        <task>
        Take this headline and naturally integrate the product name "{product_name}" into it.
        Make it sound natural and compelling while preserving the original headline's appeal.
        </task>

        <original_headline>
        {headline_text}
        </original_headline>

        <product>
        {product_name}
        </product>

        <context>
        {campaign_context}
        </context>

        <requirements>
        - Keep the headline under 40 characters
        - Make the product name integration feel natural, not forced
        - Preserve the original headline's emotional appeal and message
        - Use one of these integration strategies intelligently:
          1. Natural substitution (replace generic terms with product name)
          2. Smooth prefixing (e.g., "Deriv: [headline]" only if it flows well)
          3. Contextual insertion (weave product name into the sentence naturally)
          4. Strategic positioning (place product name where it enhances meaning)
        - If the headline is already perfect, you can make minor improvements while adding the product name
        </requirements>

        <output_format>
        Return ONLY the improved headline text, nothing else. No quotes, no explanations.
        </output_format>
        """
        
        response = llm.invoke([
            {"role": "system", "content": "You are an expert copywriter specializing in creating compelling, product-focused headlines. You excel at naturally integrating brand names into existing headlines while maintaining their appeal."},
            {"role": "user", "content": prompt}
        ])
        
        improved_headline = response.content.strip()
        
        # Validate the result
        if (len(improved_headline) <= 40 and 
            product_name.lower() in improved_headline.lower() and
            improved_headline != headline_text):
            logger.info(f"AI-enhanced headline: '{headline_text}' → '{improved_headline}'")
            return improved_headline
        else:
            logger.warning(f"AI headline enhancement failed validation, using fallback")
            return inject_product_name_fallback(headline_text, product_name)
            
    except Exception as e:
        logger.error(f"Error in AI headline injection: {e}")
        return inject_product_name_fallback(headline_text, product_name)

def inject_product_name_fallback(headline_text: str, product_name: str) -> str:
    """
    Fallback rule-based injection when AI is unavailable.
    """
    injection_patterns = [
        f"{product_name}: {headline_text}",  # Prefix
        f"{headline_text} on {product_name}",  # Suffix with "on"
        f"{headline_text} with {product_name}",  # Suffix with "with"
        f"Join {product_name} - {headline_text}",  # Join pattern
    ]
    
    for pattern in injection_patterns:
        if len(pattern) <= 40:
            return pattern
    
    return None

def generate_explicit_product_headlines(
    product_name: str, 
    campaign_description: str, 
    primary_objective: str, 
    brand_tone: str
) -> List[Dict[str, Any]]:
    """
    Use AI to generate additional headlines that explicitly mention the product name.
    """
    
    try:
        # Get OpenAI configuration
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')
        
        if not api_key:
            logger.warning("OpenAI API key not configured, using fallback headlines")
            return generate_fallback_headlines(product_name)
        
        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=SecretStr(api_key),
            temperature=0.5,  # Slightly higher for creativity
            base_url=openai_config.get('url'),
            max_tokens=300
        )
        
        prompt = f"""
        <task>
        Generate 5 compelling headlines that prominently feature the product name "{product_name}".
        Each headline should be unique, attention-grabbing, and naturally integrate the product name.
        </task>

        <product>
        {product_name}
        </product>

        <campaign_context>
        {campaign_description}
        </campaign_context>

        <objectives>
        Primary Objective: {primary_objective}
        Brand Tone: {brand_tone}
        </objectives>

        <requirements>
        - Each headline must be 25-40 characters
        - Must prominently feature "{product_name}"
        - Should align with {primary_objective} objective
        - Should match {brand_tone} tone
        - Use varied approaches: action, benefit, question, social proof, urgency
        - Make them compelling and click-worthy
        - Ensure compliance with financial trading regulations
        </requirements>

        <examples_structure>
        - Action: "Start [product] trading today"  
        - Benefit: "Grow wealth with [product]"
        - Question: "Ready for [product] profits?"
        - Social: "Join [product] traders"
        - Urgency: "Limited [product] access"
        </examples_structure>

        <output_format>
        Return as JSON array with exactly 5 headlines:
        [
            {{"text": "headline text", "approach": "action/benefit/question/social/urgency"}},
            ...
        ]
        </output_format>
        """
        
        response = llm.invoke([
            {"role": "system", "content": "You are an expert headline copywriter for financial trading platforms. You create compelling, compliant headlines that drive engagement and conversions."},
            {"role": "user", "content": prompt}
        ])
        
        try:
            headlines_data = json.loads(response.content.strip())
            
            explicit_headlines = []
            for headline_obj in headlines_data:
                headline_text = headline_obj.get("text", "")
                approach = headline_obj.get("approach", "direct")
                
                if (headline_text and 
                    len(headline_text) <= 40 and 
                    product_name.lower() in headline_text.lower()):
                    
                    explicit_headlines.append({
                        "text": headline_text,
                        "char_count": len(headline_text),
                        "compliance": "ai_generated_explicit",
                        "hook_archetype": f"{approach.title()} Hook",
                        "approach_used": f"AI-generated {approach} approach",
                        "voice_applied": f"{brand_tone} with product focus"
                    })
            
            if len(explicit_headlines) >= 3:
                logger.info(f"Generated {len(explicit_headlines)} AI-powered explicit headlines")
                return explicit_headlines[:5]  # Return max 5
            else:
                logger.warning("AI generated insufficient valid headlines, using fallback")
                return generate_fallback_headlines(product_name)
                
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI headline response: {e}")
            return generate_fallback_headlines(product_name)
            
    except Exception as e:
        logger.error(f"Error generating AI explicit headlines: {e}")
        return generate_fallback_headlines(product_name)

def generate_fallback_headlines(product_name: str) -> List[Dict[str, Any]]:
    """
    Generate fallback headlines when AI is unavailable.
    """
    fallback_headlines = [
        f"Join {product_name} today",
        f"Try {product_name} free", 
        f"Start with {product_name}",
        f"{product_name} made easy",
        f"Unlock {product_name}",
    ]
    
    explicit_headlines = []
    for headline_text in fallback_headlines:
        if len(headline_text) <= 40:
            explicit_headlines.append({
                "text": headline_text,
                "char_count": len(headline_text),
                "compliance": "fallback_template",
                "hook_archetype": "Command Hook",
                "approach_used": "Template-based",
                "voice_applied": "Simple and direct"
            })
    
    return explicit_headlines[:3]

@tool("product_aware_headline_generator", args_schema=ProductAwareHeadlineInputSchema)
def product_aware_headline_generator_func(
    product_name: str,
    campaign_description: str,
    primary_objective: str = "drive_sales",
    brand_tone: str = "professional",
    use_tree_of_thoughts: bool = True
) -> Dict[str, Any]:
    """Generate headlines that explicitly mention the product name using advanced Tree of Thoughts methodology"""
    return product_aware_headline_generator_impl(
        product_name=product_name,
        campaign_description=campaign_description,
        primary_objective=primary_objective,
        brand_tone=brand_tone,
        use_tree_of_thoughts=use_tree_of_thoughts
    ) 