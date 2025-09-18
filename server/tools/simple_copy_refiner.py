from services.config_service import config_service
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
import logging
from services.visual_ad_generation_service import AdCampaign, SimpleCopy

logger = logging.getLogger(__name__)

def generate_final_copy(psychology_technique: str, campaign: AdCampaign, copy: SimpleCopy) -> str:

    system_prompt = f"""
You are a master copywriter specializing in direct response advertising and conversion optimization.
Your expertise lies in transforming good copy into exceptional, highly engaging copy that drives action.

**Your Task:**
Refine and enhance the provided advertising copy to make it more engaging, persuasive, and action-oriented while preserving and enhancing the psychological technique already embedded in it.

**Mandatory Requirements:**
1. Include the tag `<referalLink>` exactly once in the copy where a clickable link would naturally fit
2. Make the copy more engaging and compelling than the original
3. Maintain the core message and intent of the original copy
4. **CRITICAL**: The original copy uses the psychological technique: `{psychology_technique}`. You must preserve this technique and enhance it where possible to maximize its persuasive impact
5. Use persuasive language techniques to increase conversion potential
6. Keep the copy concise yet impactful

**Output Format:**
Return ONLY the refined copy as plain text. No explanations, no additional formatting, just the final polished copy with the `<referalLink>` tag included.
"""

    user_prompt = f"""
    Refine and enhance the following advertising copy to make it more engaging and conversion-focused.

    **IMPORTANT**: The original copy incorporates the psychological technique: `{psychology_technique}`
    You must preserve this psychological approach and enhance it where possible.

    Original Copy to Refine:
    {copy.copy}

    Campaign Context:
    Headline: {copy.headline}
    Sub-headline: {copy.subHeadline}
    
    Campaign Brief: {campaign.campaign_brief}
    Primary Objective: {campaign.primary_objective}
    Brand Tone: {campaign.brand_tone}
    Target Audience: {campaign.target_audience}

    Transform this copy into a 2 liner more compelling, action-oriented version that:
    1. Retains and enhances the `{psychology_technique}` psychological technique
    2. Resonates strongly with the target audience
    3. Includes the `<referalLink>` tag where users would naturally click to take action
    4. Maintains the persuasive elements that are already working in the original copy

    """

    try:
        # Get OpenAI configuration from config service
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')

        if not api_key:
            raise ValueError("OpenAI API key is not configured. Please configure it in Settings.")

        # Get other config values
        base_url = openai_config.get('url', None)
        model = "gpt-4o"  # Use available model from config

        llm = ChatOpenAI(
            model=model,
            api_key=SecretStr(api_key),
            base_url=base_url,
        )

        # Build Chat input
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

        # Get the refined copy
        refined_copy = response.content.strip()
        
        # Ensure the <referalLink> tag is included (fallback if AI missed it)
        if "<referalLink>" not in refined_copy:
            refined_copy = "Ready to get started? Click here to begin your journey!<referalLink>"
            logger.warning("Added missing <referalLink> tag to refined copy")
        
        logger.info(f"Generated refined copy with {len(refined_copy)} characters")
        
        return refined_copy

    except Exception as e:
        # Fallback refined copy if API call fails
        logger.error(f"Error in generate_final_copy: {e}")
        
        # Create a simple enhanced version of the original copy with referral link
        original_copy = copy.copy if copy.copy else "Discover amazing opportunities with us!"
        fallback_copy = f"{original_copy} Ready to get started? Click here to begin your journey!<referalLink>"
        
        return fallback_copy

def finalize_copy(copy:str, referal_link:str) -> str:
    return copy.replace("<referalLink>", referal_link)

