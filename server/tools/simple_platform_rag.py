from tools.utils.document_loader import load_docx_text
from typing import List, Dict, Any
from services.visual_ad_generation_service import AdCampaign, PlatformContextAssessment, PlatformContextSummary
from services.config_service import config_service
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
import logging
from tools.simple_campaign_strategy_generator import extract_json_from_response

logger = logging.getLogger(__name__)
# Platform context mappings (new for agentic RAG)
PLATFORM_CONTEXT = {
    "Deriv cTrader": "documents/platforms/Deriv cTrader_ Platform Guide.docx", 
    "Deriv MT5": "documents/platforms/Deriv MT5_ Platform Guide.docx", 
    "DerivX": "documents/platforms/DerivX_ Platform Guide.docx",
    "Deriv Bot":"documents/platforms/Deriv Bot.docx",
    "Deriv Go":"documents/platforms/Deriv Go.docx",
    "Deriv SmartTrader":"documents/platforms/SmartTrader V2.docx",
}


def get_platform_context(platform_name: str) -> str:
    """Get platform context document content for a given platform name"""
    if platform_name not in PLATFORM_CONTEXT:
        raise ValueError(f"Platform {platform_name} not found in available platforms")
    
    return load_docx_text(PLATFORM_CONTEXT[platform_name])

def get_product_document(product_name: str) -> str:
    """Get product document content for a given product name"""
    PRODUCT_DOCS = {
        "Digital Options": "documents/products/Digital Options_ Trading Guide.docx",
        "CFDs": "documents/products/CFD_ Trading Guide.docx",
        "Turbos": "documents/products/Turbos_ Trading Guide.docx"
    }
    if product_name not in PRODUCT_DOCS:
        raise ValueError(f"Product {product_name} not found in available products")
    return load_docx_text(PRODUCT_DOCS[product_name])

def get_available_platforms() -> List[str]:
    """Get list of available platform names"""
    return list(PLATFORM_CONTEXT.keys()) 

def assess_context_needs(campaign: AdCampaign) -> PlatformContextAssessment:
    """Analyze campaign to determine if additional platform context is needed"""
        
    available_platforms = get_available_platforms()
    system_prompt =f"""You are an expert marketing analyst. Your task is to analyze the given campaign strategy and product rules to determine if additional platform context would be beneficial for generating effective headlines and sub-headlines.

Available platforms for additional context: f{available_platforms}

Campaign Strategy:
- Campaign Brief: {campaign.campaign_brief}
- Primary Objective: {campaign.primary_objective}
- Brand Tone: {campaign.brand_tone}
- Target Audience: {campaign.target_audience}


Analyze the campaign requirements and determine:
1. Does this campaign need additional platform-specific context to create compelling headlines?
2. Which platforms (if any) would provide relevant context?
3. Why would this additional context be beneficial?

Consider factors like:
- Whether the campaign targets specific trading platforms or features
- If the brand tone suggests platform-specific messaging
- Whether the target audience would benefit from platform-specific benefits
- If the product rules mention platform-specific compliance requirements


Respond in JSON format with:
- "needs_additional_context": boolean
- "relevant_platforms": array of platform names (empty if none needed)
- "reasoning": string explaining your decision

<instructions>
Respond with ONLY valid JSON that contains EXACTLY these four fields, nothing else. No explanations or commentary. Example format:
{{
  "needs_additional_context":True,
  "relevant_platforms": []
  "reasoning": ""
}}
</instructions>
Example: If the campaign is about advanced trading tools for professional traders, platforms like "DerivX" or "Deriv MT5" might provide relevant context about sophisticated features.
"""

    user_prompt = "Analyze this campaign and determine platform context needs"


    try:
        # Get OpenAI configuration from config service
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')

        if not api_key:
            raise ValueError("OpenAI API key is not configured. Please configure it in Settings.")

        # Get other config values
        base_url = openai_config.get('url', None)
        max_tokens = openai_config.get('max_tokens', 8192)
        model = "gpt-4o"  # Use available model from config

        llm = ChatOpenAI(
            model=model,
            api_key=SecretStr(api_key),
            base_url=base_url,
            max_tokens=max_tokens
        )

        conversation = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # Invoke LLM
        response = llm.invoke(conversation)

        if not hasattr(response, "content"):
            raise RuntimeError("LLM response missing .content property.")

        logger.info(f"OpenAI LLM invoked with model {model}. Response length: {len(response.content) if response.content else 0}")
        logger.debug(f"Response preview: {response.content[:200] if response.content else 'EMPTY'}")

        data = extract_json_from_response(response.content)
        for field in ["needs_additional_context", "relevant_platforms", "reasoning"]:
            if field not in data:
                raise ValueError(f"Missing expected field '{field}' in LLM response: {response.content[:100]}...")

        return PlatformContextAssessment(
            needs_additional_context=data["needs_additional_context"],
            relevant_platforms=data["relevant_platforms"],
            reasoning=data["reasoning"],
        )

    except Exception as e:
        logger.error(f"Error in query_openai_llm: {str(e)}")
        raise RuntimeError(f"LLM query failed: {str(e)}")

def summarize_platform_context(
        platform_name: str, 
        platform_content: str, 
        campaign: AdCampaign
    ) -> PlatformContextSummary:
    """Summarize platform context based on campaign requirements"""
        

    system_prompt = f"""You are an expert content analyst. Your task is to extract and summarize the most relevant information from the platform documentation that would be useful for creating headlines and sub-headlines for the given campaign.

Campaign Context:
- Primary Objective: {campaign.primary_objective}
- Brand Tone: {campaign.brand_tone}
- Target Audience: {campaign.target_audience}

Platform Documentation:
{platform_content}

Extract and summarize:
1. Key features and capabilities that align with the campaign objective
2. Unique selling points that would resonate with the target audience
3. Platform-specific benefits that match the brand tone
4. Technical capabilities that support the campaign goals

Focus on information that would help create compelling, platform-specific headlines and sub-headlines.

Respond in JSON format with:
- "platform_name": the platform name
- "relevant_content": a concise summary (2-3 sentences) of the most relevant information
- "key_features": array of 3-5 key features/benefits that align with the campaign
<instructions>
Respond with ONLY valid JSON that contains EXACTLY these four fields, nothing else. No explanations or commentary. Example format:
{{
  "platform_name":True,
  "relevant_content": []
  "key_features": ""
}}
</instructions>
Keep the summary focused and actionable for headline generation."""

    user_prompt = "Summarize the platform context for campaign headline generation"
    
    try:
        # Get OpenAI configuration from config service
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')

        if not api_key:
            raise ValueError("OpenAI API key is not configured. Please configure it in Settings.")

        # Get other config values
        base_url = openai_config.get('url', None)
        max_tokens = openai_config.get('max_tokens', 8192)
        model = "gpt-4o"  # Use available model from config

        llm = ChatOpenAI(
            model=model,
            api_key=SecretStr(api_key),
            base_url=base_url,
            max_tokens=max_tokens
        )

        conversation = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # Invoke LLM
        response = llm.invoke(conversation)

        if not hasattr(response, "content"):
            raise RuntimeError("LLM response missing .content property.")

        logger.info(f"OpenAI LLM invoked with model {model}. Response length: {len(response.content) if response.content else 0}")
        logger.debug(f"Response preview: {response.content[:200] if response.content else 'EMPTY'}")

        data = extract_json_from_response(response.content)
        for field in ["platform_name", "relevant_content", "key_features"]:
            if field not in data:
                raise ValueError(f"Missing expected field '{field}' in LLM response: {response.content[:100]}...")

        return PlatformContextSummary(
            platform_name=data["platform_name"],
            relevant_content=data["relevant_content"],
            key_features=data["key_features"],
        )

    except Exception as e:
        logger.error(f"Error in query_openai_llm: {str(e)}")
        return PlatformContextSummary(
                platform_name=platform_name,
                relevant_content=f"Platform documentation for {platform_name} with advanced trading features and professional tools.",
                key_features=["Advanced trading tools", "Professional interface", "Real-time analytics"]
        )

def assess_and_retrieve_platform_context(
        campaign_result: Dict[str, Any], 
    ) -> tuple[PlatformContextAssessment, List[PlatformContextSummary]]:
        """Agentic assessment and retrieval of platform context"""
        
        # Create AdCampaign object from campaign_result
        if not campaign_result.get("success", False):
            raise ValueError("Campaign result indicates failure")
        
        extracted_params = campaign_result.get("extracted_parameters", {})
        metadata = campaign_result.get("metadata", {})
        
        # Create AdCampaign from campaign_result structure
        campaign = AdCampaign(
            campaign_brief=extracted_params.get('core_concept', 'Trading platform campaign'),
            primary_objective=metadata.get('campaign_goal', 'user acquisition and engagement'),
            brand_tone=extracted_params.get('brand_voice', 'professional').lower(),
            target_audience=', '.join(extracted_params.get('target_audience_segments', ['traders']))
        )
        
        # Step 1: Assess if additional context is needed
        assessment = assess_context_needs(campaign)
        
        platform_summaries = []
        
        if assessment.needs_additional_context and assessment.relevant_platforms:
            # Step 2: Retrieve and summarize each relevant platform's context
            for platform_name in assessment.relevant_platforms:
                try:
                    # Retrieve platform document
                    platform_content = get_platform_context(platform_name)
                    
                    # Summarize the content based on campaign needs
                    summary = summarize_platform_context(
                        platform_name, platform_content, campaign
                    )
                    platform_summaries.append(summary)
                
                except Exception as e:
                    print(f"Error processing platform {platform_name}: {str(e)}")
                    platform_summaries.append(str(e))
                    continue
        
        return assessment, platform_summaries