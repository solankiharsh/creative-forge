from services.config_service import config_service
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
import logging
from typing import List
from services.visual_ad_generation_service import AdCampaign, PlatformContextSummary, SimpleCopy
from tools.simple_campaign_strategy_generator import extract_json_from_response
import json

logger = logging.getLogger(__name__)

def extract_json_from_markdown(content: str) -> str:
    """Extract JSON from markdown code blocks"""
    content = content.strip()
    
    # Handle various markdown code block formats
    if content.startswith('```json\n'):
        content = content[8:]  # Remove ```json\n
    elif content.startswith('```json'):
        content = content[7:]  # Remove ```json
    elif content.startswith('```\n'):
        content = content[4:]  # Remove ```\n
    elif content.startswith('```'):
        content = content[3:]  # Remove ```
    
    if content.endswith('\n```'):
        content = content[:-4]  # Remove \n```
    elif content.endswith('```'):
        content = content[:-3]  # Remove ```
    
    return content.strip()

def generate_simple_copy_with_context(
        psychology_technique: str,
        campaign: AdCampaign, 
        product_doc: str, 
        platform_contexts: List[PlatformContextSummary] = None
    ) -> List[SimpleCopy]:
    """Generate 3 headline, sub-headline, and copy pairs with optional platform context"""
        
    # Prepare additional context section
    additional_context = ""
    if platform_contexts:
        additional_context = "\n\nAdditional Platform Context:\n"
        for ctx in platform_contexts:
            additional_context += f"\n{ctx.platform_name}:\n"
            additional_context += f"- Overview: {ctx.relevant_content}\n"
            additional_context += f"- Key Features: {', '.join(ctx.key_features)}\n"
    
    system_prompt = f"""
You are Bill Bernbach, the legendary advertising copywriter known for simplicity, wit, clarity, and deep consumer empathy.
Write copy that is honest, conversational, and powerful—always putting the audience at the center.

**Mandatory Instruction:**  
Incorporate the following psychological technique into the messaging to maximize persuasive impact:  
`{psychology_technique}`

**Output Format:**  
Return in the form of an array of objects.
Each object must include:
- `headline` ( must be punchy & attention-grabbing)
- `subHeadline` ( must provide longer supporting detail)
- `copy` (must be powerful and persuasive)
<instructions>
Respond with ONLY array of objects with valid JSON that contains EXACTLY these three fields, nothing else. No explanations or commentary. Example format:

[{{
"headline": "Your punchy headline here",
"subHeadline": "Supporting detail here",,
"copy": "🌟 Thousands have already made the switch—why not you? Experience the difference that everyone’s talking about. Join our growing family and enjoy exclusive benefits. Don’t miss your chance—be part of something special today!"
}}]
</instructions>

"""

    user_prompt =  f"""
    Generate 3 headline and sub-headline pairs in Bernbach style for the following campaign.

    Campaign Brief:
    {campaign.campaign_brief}

    Primary Objective: {campaign.primary_objective}
    Brand Tone: {campaign.brand_tone}
    Target Audience: {campaign.target_audience}
    Product Documentation:
    {product_doc}


    {additional_context}      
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
        cleaned_content = extract_json_from_markdown(response.content)
        # Step 1: Parse the string into Python objects
        try:
            copies_json = json.loads(cleaned_content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Response content is not valid JSON: {e}")

        # Step 2: Iterate, validate, instantiate
        copies = []
        for idx, copy in enumerate(copies_json):
            for field in ["headline", "subHeadline", "copy"]:
                if field not in copy:
                    raise ValueError(
                        f"Missing expected field '{field}' in LLM response: {str(copy)[:100]}..."
                    )
            copies.append(SimpleCopy(**copy))

        # Return as AdCampaign dataclass (assumes import from your codebase)
        return copies

    except Exception as e:
        # Fallback headlines if parsing fails
        logger.error(f"Error in generate_simple_copy_with_context: {e}") 
        return [
            SimpleCopy(
                headline="Trade Like a Pro",
                subHeadline="Advanced tools for serious traders",   
                copy="Trade like a pro with our advanced tools for serious traders"
            ),
            SimpleCopy(
                headline="Unlock Market Potential", 
                subHeadline="Professional trading platform with powerful features",
                copy="Unlock market potential with our professional trading platform with powerful features"
            ),
            SimpleCopy(
                headline="Your Trading Edge",
                subHeadline="Sophisticated tools for market success",
                copy="Your trading edge with our sophisticated tools for market success"
            )
        ]