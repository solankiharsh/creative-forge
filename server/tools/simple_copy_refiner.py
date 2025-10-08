from services.config_service import config_service
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
import logging
from services.visual_ad_generation_service import AdCampaign, SimpleCopy
import re

logger = logging.getLogger(__name__)

def is_valid_link_tag_usage(text):
    # Regex to match <a href=referalLink> ... </a>
    pattern = r'<a\s+href=referalLink>([\s\S]+?)</a>'

    matches = re.findall(pattern, text)
    # There must be exactly one match
    if len(matches) != 1:
        return False

    anchor_text = matches[0].strip()
    # Ensure anchor text isn't just placeholder dots (.....) or empty/whitespace
    if anchor_text == "....." or not anchor_text or anchor_text == "..." or set(anchor_text) <= {'.'}:
        return False

    # Ensure start tag appears before end tag
    start_tag = '<a href=referalLink>'
    end_tag = '</a>'
    start_idx = text.find(start_tag)
    end_idx = text.find(end_tag)
    if start_idx == -1 or end_idx == -1 or start_idx > end_idx:
        return False

    return True

def is_valid_link_usage(text):
    if "<referalLink>" in text and text.count("<referalLink>") == 1:
        return True
    else:
        return False

def generate_final_copy(psychology_technique: str, campaign: AdCampaign, copy: SimpleCopy) -> str:

    system_prompt = f"""
You are a master direct response copywriter with deep expertise in conversion optimization and psychological persuasion. Your specialty is upgrading good advertising copy into irresistible, action-driving messages.

**Your Task:**  
Elevate the provided advertising copy so it is maximally engaging, persuasive, and action-oriented—while not only preserving, but amplifying, the embedded psychological technique.

**Instructions (follow precisely):**
1. Insert the tag <referalLink>` exactly once, in the end of the copy naturally for a clickable call-to-action.
2. **DO NOT** change <referalLink>, use precisely <referalLink> (post-processing will handle the URL).
3. Make the copy notably more compelling, engaging, and conversion-focused than the original.
4. Maintain the original message and intent.
5. **VITAL:** The original copy uses this technique: `{psychology_technique}`. You must keep and strengthen this technique to maximize its persuasive impact.
6. Apply powerful, concise persuasion throughout—employ proven direct response copywriting strategies.
7. Keep the copy succinct but impactful.

**Output:**  
Return ONLY the polished copy as plain text, including the <referalLink> tag exactly as specified. No explanations or extra formatting—just your best, final copy.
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

    Transform this copy into a 2 liner (maximum 15 tokens) more compelling, action-oriented version that:
    1. Retains and enhances the `{psychology_technique}` psychological technique
    2. Resonates strongly with the target audience
    3. Includes the <referalLink> tag at the end naturally where users would naturally click to take action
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
        model = "gpt-5-chat-latest"  # Use available model from config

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
        
        # Ensure the <a href=referalLink> tag is included (fallback if AI missed it)
        logger.info(f"Refined copy: {refined_copy}")
        valid_link = is_valid_link_usage(refined_copy)
        if not valid_link:
            logger.info(f"Invalid link usage: {refined_copy}")
            refined_copy = "Unlock the opportunity you deserve—don’t let this chance slip by. Take the next step now and see the difference for yourself. Start your journey to better results today: <referalLink>"
            logger.warning("Added missing `<referalLink>` tag to refined copy")
        
        logger.info(f"Generated refined copy with {len(refined_copy)} characters")
        
        return refined_copy

    except Exception as e:
        # Fallback refined copy if API call fails
        logger.error(f"Error in generate_final_copy: {e}")
        
        # Create a simple enhanced version of the original copy with referral link
        fallback_copy = "Unlock the opportunity you deserve—don’t let this chance slip by. Take the next step now and see the difference for yourself. Start your journey to better results today: <referalLink>"
        
        return fallback_copy

def finalize_copy(caption:str, referal_link:str, psychology_technique: str, campaign: AdCampaign, copy: SimpleCopy) -> str:
    if is_valid_link_usage(caption):
        # Just replace the referalLink with the referal_link
        logger.info(f"Caption already contains the tag <referalLink>")
        return caption.replace("<referalLink>", f"{referal_link}")
    else:
        # Use AI To inject the tag
        logger.info(f"Additional Step to inject the tag <referalLink> into the copy")
        final_copy = generate_final_copy(psychology_technique, campaign, copy)
        return final_copy.replace("<referalLink>", f"{referal_link}")

