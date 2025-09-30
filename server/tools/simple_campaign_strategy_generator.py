from langchain_openai import ChatOpenAI
from pydantic import SecretStr
from typing import Optional
from services.config_service import config_service
import logging
from services.visual_ad_generation_service import AdCampaign
import json
import re


logger = logging.getLogger(__name__)

def extract_json_from_response(response_content: str) -> dict:
    """Extract JSON from OpenAI response, handling markdown and other formatting"""
    if not response_content or not response_content.strip():
        raise ValueError("Empty response content")

    # Try direct JSON parsing first
    try:
        return json.loads(response_content.strip())
    except json.JSONDecodeError:
        pass

    # Try to extract JSON from markdown code blocks - improved patterns
    json_patterns = [
        r'```json\s*(.*?)\s*```',
        r'```\s*(.*?)\s*```',
        r'`(.*?)`'
    ]

    for pattern in json_patterns:
        matches = re.findall(pattern, response_content, re.DOTALL | re.MULTILINE)
        for match in matches:
            try:
                return json.loads(match.strip())
            except json.JSONDecodeError:
                continue

    # Try to find JSON object - improved pattern for nested objects
    json_pattern = r'(\{(?:[^{}]|{[^{}]*})*\})'
    matches = re.findall(json_pattern, response_content, re.DOTALL)

    for match in matches:
        try:
            return json.loads(match.strip())
        except json.JSONDecodeError:
            continue

    # If no JSON found, log the full response and raise error
    logger.error(f"Could not extract JSON from response. Full content: {response_content}")
    raise ValueError(f"No valid JSON found in response: {response_content[:100]}...")

def generate_campaign(product_name: str, product_doc: str) -> AdCampaign:
    """Generate ad campaign strategy (same as static implementation)"""
        
    system_prompt =f"""
You are an expert marketing strategist.
Your task: Given the product documentation below, generate a comprehensive advertising campaign plan, ensuring professionalism and clarity.

Product Documentation:
{product_doc}

Generate the following components as distinct fields:
- campaign_brief: A clear, detailed campaign overview (succinct but complete).
- primary_objective: The main, focused goal of this campaign (e.g., "Increase signups", "Boost brand awareness").
- brand_tone: The brand voice/tone best suited for the campaign (e.g., "Professional", "Friendly", "Urgent & Action-Oriented").
- target_audience: The specific audience segment(s) this campaign should address (e.g., "Millennial investors in the UK", or "SMB decision-makers worldwide").

<instructions>
Respond with ONLY valid JSON that contains EXACTLY these four fields, nothing else. No explanations or commentary. Example format:

{{
  "campaign_brief": "Concise strategic summary of the campaign.",
  "primary_objective": "Clear, singular goal.",
  "brand_tone": "Chosen tone, e.g. 'Professional'.",
  "target_audience": "Intended audience segment."
}}
</instructions>
        """

    user_prompt = f"Generate an ad campaign strategy for {product_name}"


    try:
        # Get OpenAI configuration from config service
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')

        if not api_key:
            raise ValueError("OpenAI API key is not configured. Please configure it in Settings.")

        # Get other config values
        base_url = openai_config.get('url', None)
        max_tokens = openai_config.get('max_tokens', 8192)
        model = "gpt-5-chat-latest"  # Use available model from config

        llm = ChatOpenAI(
            model=model,
            api_key=SecretStr(api_key),
            base_url=base_url,
            max_tokens=max_tokens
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

        # --- HERE: extract JSON dict and instantiate AdCampaign ---
        data = extract_json_from_response(response.content)
        for field in ["campaign_brief", "primary_objective", "brand_tone", "target_audience"]:
            if field not in data:
                raise ValueError(f"Missing expected field '{field}' in LLM response: {response.content[:100]}...")

        # Return as AdCampaign dataclass (assumes import from your codebase)
        return AdCampaign(
            campaign_brief=data["campaign_brief"],
            primary_objective=data["primary_objective"],
            brand_tone=data["brand_tone"],
            target_audience=data["target_audience"]
        )

    except Exception as e:
        logger.error(f"Error in query_openai_llm: {str(e)}")
        raise RuntimeError(f"LLM query failed: {str(e)}")