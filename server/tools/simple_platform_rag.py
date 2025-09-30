from tools.utils.document_loader import load_docx_text
from typing import List, Dict, Any
from services.visual_ad_generation_service import AdCampaign, PlatformContextAssessment, PlatformContextSummary
from services.config_service import config_service
from langchain_openai import ChatOpenAI
from langfuse import Langfuse
import os
from pydantic import SecretStr
import logging
from tools.simple_campaign_strategy_generator import extract_json_from_response
from langfuse import Langfuse


langfuse = Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST"),
)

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
    import os
    from pathlib import Path
    
    # Define the base products directory
    base_dir = Path("documents/products")
    
    # Handle hierarchical product structure - support both "/" and " - " separators
    if "/" in product_name or " - " in product_name:
        # Split on either "/" or " - "
        if " - " in product_name:
            category, subcategory = product_name.split(" - ", 1)
        else:
            category, subcategory = product_name.split("/", 1)
        
        # Try to find the specific subcategory document first
        try:
            if category == "Digital Options":
                # Map subcategory names to actual file names
                subcategory_mapping = {
                    "Touch/No Touch": "Touch_No Touch",
                    "Ends Between/Outside": "In_Out",
                    "Stays Between/Goes Outside": "In_Out", 
                    "Asian Up/Down": "High_Low Ticks",
                    "Only Ups/Only Downs": "High_Low Ticks",
                    "Reset Call/Reset Put": "Reset Call_Reset Put",
                    "Higher/Lower": "Rise_Fall & Higher_Lower",
                    "Rise/Fall": "Rise_Fall & Higher_Lower",
                    "Matches/Differs": "Digits",
                    "Even/Odd": "Digits",
                    "Over/Under": "Digits"
                }
                
                # Use mapped filename or fallback to original
                file_subcategory = subcategory_mapping.get(subcategory, subcategory.replace("/", "_"))
                product_path = base_dir / "digital-options" / f"Digital Options_ {file_subcategory} Trading Guide.docx"
            else:
                # For other categories with subcategories (future expansion)
                product_path = base_dir / category.lower().replace(" ", "-") / f"{subcategory}_ Trading Guide.docx"
            
            if product_path.exists():
                return load_docx_text(str(product_path))
        except Exception as e:
            logger.warning(f"Failed to load subcategory document for {product_name}: {e}")
        
        # Fallback to main category document if subcategory document doesn't exist
        logger.info(f"Subcategory document not found for {product_name}, falling back to main category: {category}")
        return get_product_document(category)
    else:
        # This is a main category
        category_mapping = {
            "Digital Options": ("digital-options", "Digital Options_ Trading Guide.docx"),
            "Vanilla Options": ("vanilla-options", "Vanilla Options_ Trading Guide.docx"),
            "Multipliers": ("multipliers", "Multipliers_ Trading Guide.docx"),  # May not exist yet
            "Accumulators": ("accumulators", "Accumulators_ Trading Guide.docx"),
            "Turbo Options": ("turbos", "Turbos_ Trading Guide.docx"),
            "CFDs": ("cfds", "Cfds_ Trading Guide.docx"),  # Note: lowercase 'f' in filename
            "Lookbacks": ("lookbacks", "Lookbacks_ Trading Guide.docx"),
            "Business": ("business", "Business_ Trading Guide.docx")
        }
        
        if product_name in category_mapping:
            category_dir, filename = category_mapping[product_name]
            product_path = base_dir / category_dir / filename
        else:
            # Generic fallback for unmapped categories
            category_dir = product_name.lower().replace(" ", "-")
            product_path = base_dir / category_dir / f"{product_name}_ Trading Guide.docx"
    
    if not product_path.exists():
        # Final fallback: try to find any document in the category directory
        if product_name in category_mapping:
            category_dir, _ = category_mapping[product_name]
            fallback_dir = base_dir / category_dir
            if fallback_dir.exists():
                # Look for any .docx file in the directory
                for doc_file in fallback_dir.iterdir():
                    if doc_file.is_file() and doc_file.suffix == ".docx":
                        logger.info(f"Using fallback document: {doc_file}")
                        return load_docx_text(str(doc_file))
        
        raise ValueError(f"Product document not found: {product_path}")
    
    return load_docx_text(str(product_path))

def get_available_platforms() -> List[str]:
    """Get list of available platform names"""
    return list(PLATFORM_CONTEXT.keys())

def get_available_products() -> Dict[str, Any]:
    """Get hierarchical list of available products and their subcategories"""
    import os
    from pathlib import Path
    
    base_dir = Path("documents/products")
    products = {}
    
    if not base_dir.exists():
        return products
    
    # Scan all directories in the products folder
    for item in base_dir.iterdir():
        if item.is_dir():
            category_name = item.name.replace("-", " ").replace("_", " ").title()
            # Special handling for digital-options directory
            if item.name == "digital-options":
                category_name = "Digital Options"
                subcategories = []
                
                # Look for subcategory documents
                for doc_file in item.iterdir():
                    if doc_file.is_file() and doc_file.suffix == ".docx":
                        filename = doc_file.stem
                        if filename.startswith("Digital Options_") and filename != "Digital Options_ Trading Guide":
                            # Extract subcategory name
                            subcategory = filename.replace("Digital Options_ ", "").replace(" Trading Guide", "")
                            subcategories.append({
                                "name": subcategory,
                                "value": f"Digital Options/{subcategory}",
                                "path": str(doc_file)
                            })
                
                products[category_name] = {
                    "name": category_name,
                    "value": category_name,
                    "path": str(item / "Digital Options_ Trading Guide.docx"),
                    "subcategories": subcategories
                }
            else:
                # Other categories
                main_doc = item / f"{category_name}_ Trading Guide.docx"
                if main_doc.exists():
                    products[category_name] = {
                        "name": category_name,
                        "value": category_name,
                        "path": str(main_doc),
                        "subcategories": []
                    }
    
    return products 

def assess_context_needs(campaign: AdCampaign) -> PlatformContextAssessment:
    """Analyze campaign to determine if additional platform context is needed"""
        
    available_platforms = get_available_platforms()
    fallback_system_prompt =f"""You are an expert marketing analyst. Your task is to analyze the given campaign strategy and product rules to determine if additional platform context would be beneficial for generating effective headlines and sub-headlines.

Available platforms for additional context: {available_platforms}

Campaign Strategy:
- Campaign Brief: {campaign.campaign_brief}
- Primary Objective: {campaign.primary_objective}
- Brand Tone: {campaign.brand_tone}
- Target Audience: {campaign.target_audience}


Analyze the campaign requirements and determine:
1. Does this campaign need additional platform-specific context to create compelling headlines?
2. Which platforms (if any) would provide relevant context?
3. Why would this additional context be beneficial?

IMPORTANT: Only recommend additional platform context if you are HIGHLY CONFIDENT (90%+ certainty) that:
- The campaign explicitly mentions or strongly implies platform-specific features
- The platform context would SIGNIFICANTLY improve headline quality
- Generic headlines would be insufficient for the campaign goals

Consider factors like:
- Whether the campaign targets specific trading platforms or features
- If the brand tone suggests platform-specific messaging
- Whether the target audience would benefit from platform-specific benefits
- If the product rules mention platform-specific compliance requirements

Only recommend platform context when you find EXPLICIT evidence of:
- Direct platform mentions in campaign brief (e.g., "MT5 features campaign")
- Technical feature requirements that are platform-specific
- Compliance requirements mentioning specific platform regulations
- Target audience defined by platform usage (e.g., "existing MT5 users")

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
    prompt = langfuse.get_prompt(name="simple_rag/access_context_need")
    system_prompt = prompt.compile(
        available_platforms=available_platforms,
        campaign_brief=campaign.campaign_brief,
        campaign_primary_objective=campaign.primary_objective,
        campaign_brand_tone=campaign.brand_tone,
        campaign_target_audience=campaign.target_audience,
    )
    user_prompt = "Analyze this campaign and determine if platform-specific context is ESSENTIAL (not just helpful) for creating effective headlines. Only recommend fetching additional context if you have high confidence it will significantly impact campaign quality. "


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
        

    fallback_system_prompt = f"""You are an expert content analyst. Your task is to extract and summarize the most relevant information from the platform documentation that would be useful for creating headlines and sub-headlines for the given campaign.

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
    prompt = langfuse.get_prompt(name="simple_rag/summarizer")
    system_prompt = prompt.compile(
        campaign_primary_objective=campaign.primary_objective,
        campaign_brand_tone=campaign.brand_tone,
        campaign_target_audience=campaign.target_audience,
        platform_content=platform_content,
    )
    logger.info(f"System prompt: {system_prompt}")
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

