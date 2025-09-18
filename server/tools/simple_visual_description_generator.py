from services.config_service import config_service
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
import logging
from services.visual_ad_generation_service import AdCampaign, SimpleCopy

logger = logging.getLogger(__name__)

def generate_visual_description(psychology_technique: str, campaign: AdCampaign, copy: SimpleCopy) -> str:

    system_prompt = f"""
You are a creative visual director with expertise in advertising and visual storytelling.
Create a compelling visual description that translates advertising copy into a detailed visual concept.

**Mandatory Instruction:**  
Incorporate the following psychological technique into the visual elements to maximize persuasive impact:  
`{psychology_technique}`

**Output Format:**  
Return ONLY a detailed visual description as plain text. No JSON, no additional formatting, just a comprehensive description of how this advertisement should look visually.

Include details about:
- Scene description and composition
- Mood and atmospheric elements

Respond with only the visual description, nothing else.
"""

    user_prompt = f"""
    Generate a visual description concept based on the following advertising copy and campaign information.

    Copy to visualize:
    Headline: {copy.headline}
    Sub-headline: {copy.subHeadline}
    Copy: {copy.copy}

    Campaign Brief:
    {campaign.campaign_brief}

    Primary Objective: {campaign.primary_objective}
    Brand Tone: {campaign.brand_tone}
    Target Audience: {campaign.target_audience}

    Create a visual description that will effectively communicate the message to the target audience while incorporating the specified psychological technique.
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

        # Build Chat input as per your code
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

        # logger.info(f"Response: {response.content}")
        
        # Return the visual description as a string
        return response.content.strip()

    except Exception as e:
        # Fallback visual description if API call fails
        logger.error(f"Error in generate_visual_description: {e}")
        fallback_description = f"A clean, modern advertisement featuring the headline '{copy.headline}' prominently displayed with professional typography. The design uses a balanced layout with the brand's visual identity, incorporating elements that appeal to {campaign.target_audience}. The call-to-action is clearly visible and inviting."
        return fallback_description