from services.config_service import config_service
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
import logging
from typing import List
from services.visual_ad_generation_service import PlatformContextSummary

logger = logging.getLogger(__name__)

def analyze_campaign_psychology(campaign_brief: str, platform_summaries: List[PlatformContextSummary]) -> str:
    """
    Analyze the ad campaign brief and identify the key psychology technique used.
    """
    # TODO: CLEAN UP THE CONTEXT
    platform_summaries_str = "\n".join([str(summary) for summary in platform_summaries])
    system_prompt =f"""
    You are an expert in advertising psychology. Your task is to analyze the following ad campaign brief and select the most appropriate psychological techniques for creating effective ads for this product or service. 
    Do NOT create ads. Instead, extract and list the main psychological techniques that match the brief. 
    Be thorough and precise in your analysis. 

    Format your response as follows:
    Primary Techniques (Essential):
    1. <TECHNIQUE NAME> (#<ID if known>)
    - <Short bullet explaining why this is highly relevant>
    - <Another bullet with supporting evidence from brief (repeat as needed)>
    2. <TECHNIQUE NAME> (#<ID if known>)
    - <Supporting point>

    Supporting Techniques (Highly Relevant):
    3. <TECHNIQUE NAME> (#<ID if known>)
    - <Supporting bullet from brief>

    You may include numbered IDs for techniques if relevant (e.g., #07), but it is not required. 
    Focus on the quality and specificity of your justifications. Use clear, concise bullet points for each technique.
    Common techniques include: scarcity, social proof, authority, reciprocity, loss aversion, FOMO, implementation intentions, emotional appeal, consistency, and more.
    If a technique is not strongly relevant, do not include it.
    """
    user_prompt = f"""
        I want you to carefully analyze this brief and choose the most appropriate psychological technique for creating effecting ads for this product or service. I don’t want you to create the ads, I just want you to pick the right techniques. You must do this with great care and attention. The techniques must match the brief.
        
        Campaign Brief:
        {campaign_brief}
    """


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

        return response.content

    except Exception as e:
        # TODO: Add fallback Psychology technique
        logger.error(f"Error in query_openai_llm: {str(e)}")
        return "No Psychology Techniques Found"