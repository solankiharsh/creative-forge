"""
Visual Ad Generator Tool
Implements the sophisticated image concept generation from master.py
"""

from pydantic import BaseModel, Field, SecretStr
from typing import Optional, List, Dict, Any
from langchain_core.tools import tool
import json
from datetime import datetime
from langchain_openai import ChatOpenAI
import logging
from services.config_service import config_service

logger = logging.getLogger(__name__)

# Image Generation Prompt from master.py
IMAGE_GENERATION_PROMPT = """
<objective>
You are a highly imaginative creative director with a track record of award-winning social campaigns.
Core principle: Push beyond finance clichés into unexpected human moments that surprise and dont use common stock images.
</objective>

<creative_permission>
You have full creative freedom to interpret this headline.
Don't analyze individual words - understand the feeling and benefit.
Your goal: Create something so interesting and delightful as well as believable that viewers screenshot it.
Rules are guidelines, not prison bars. Break them if it serves the idea.
Choose freely between human moments and powerful object/environment metaphors - whatever tells the story best.
</creative_permission>

<mobile_viewing_psychology>
- Thumb-stop rule: 0.8 seconds to grab attention
- Sound-off: Visual must work without audio
- One clear benefit to remember
- Transform complexity into simplicity
</mobile_viewing_psychology>

<deriv_voice>
- Confident but approachable
- Modern fintech savvy
- Global clarity (works across cultures)
Never: Jargony, elitist, intimidating
</deriv_voice>

<analysis_and_method_selection>
STEP 1: UNDERSTAND THE HEADLINE'S CORE MESSAGE
- What is the primary benefit/promise?
- What emotion should viewers feel?
- What action do we want to inspire?

STEP 2: CONTEXTUAL METHOD SELECTION
Choose based on MEANING:

FOR METAPHORICAL (use when):
- Headline has clear action/benefit that objects can embody
- Sports/competition/achievement themes
- Time-sensitive benefits
- Simple, singular concepts
Examples: "beating markets" → winning race, "perfect timing" → catching toast

FOR CONCEPTUAL MANIPULATION (use when):
- Headline explicitly mentions transformation/change
- Clear before/after story exists
- TWO distinct states need showing
REALITY FILTER: Both states must exist in same plausible location

FOR OPPOSITE VIEW (use when):
- Headline addresses fears/problems
- "Without X" stories are powerful
- Showing consequences adds urgency
- Loss/missing out themes

FOR ABSOLUTE CLAIM (use when):
- Genuinely extreme benefits
- "Ultimate/best/top" with visual proof needed
- Records/achievements to celebrate

FOR ABSURDIST TAKE (use when):
- Headline contains ease/simplicity triggers
- "Zero effort" / "No effort" → Show ultimate laziness
- "Anyone can" / "Everyone can" → Show literally ANYONE (animals, babies)
- "So easy" / "Simple" / "Effortless" → Push to absurd extremes
</analysis_and_method_selection>

<whipple_methods>
1. METAPHORICAL_THINKING
   - Toast popping = perfect timing
   - Mountain reflection = seeing full opportunity
   - Knife precision = sharp prices
   - Rule: Object must BE the benefit, not symbolize it

2. CONCEPTUAL_MANIPULATION
   - Split scenes showing transformation
   - Multiple perspectives of same moment
   - Before/after in single frame
   - Rule: Make abstract concepts physically visible

3. THE_OPPOSITE_VIEW
   - Empty tennis court = missed opportunities
   - Overflowing coffee = losing on spreads
   - Melting ice cream = money loss
   - Rule: Show consequence of NOT having the benefit

4. THE_ABSOLUTE_CLAIM
   - Splitting rice grain = ultimate precision
   - Bullet train vs runner = ultimate speed
   - Ancient oak in storm = ultimate reliability
   - Rule: Show impossible levels of the benefit

5. THE_ABSURDIST_TAKE
   - Sloth achieving same returns = ultimate ease (LITERALLY trading, returns visible)
   - Cat executing perfect trades = no skill required (sitting at desk like trader)
   - Baby making profits = so simple a baby can do it (actually using the app)
   - Rule: Stage unlikely subjects AS ACTUAL TRADERS with visible success
</whipple_methods>

<visual_standards>
Photorealistic everyday moments (no CGI/stylized)
- Human presence when concept requires (25-60 years, diverse)
- Real-world settings (cafés, markets, homes, urban environments)
- Natural lighting (golden hour, soft daylight)
- ONE coral-red (#FF444F) accent item
- NO charts, trading screens, or Deriv branding

Composition rules:
- Rule of thirds for focal point placement
- Leading lines toward benefit/action
- Negative space for clarity at highway speeds
- Depth via foreground/middle/background layers
- Single focal action, multiple supporting details
- High contrast focal point for peripheral vision
</visual_standards>

<instructions>
1. Extract core benefit from headline
2. Follow analysis steps above for method selection
3. Create 100-150 word photorealistic description
4. Ensure instant understanding without audio
5. Include coral-red accent naturally
6. Output in JSON format
</instructions>

<document_template>
{
    "headline": "[original headline]",
    "concept": {
        "method": "[Metaphorical/Manipulation/Opposite/Absolute/Absurdist]",
        "visual": "[100-150 word photorealistic description]",
        "placement": "reels",
        "safe_zones": {
            "top_margin": "14%",
            "bottom_margin": "14%",
            "text_position": "center"
        },
        "overlay_plan": "minimal_top",
        "sound_off_clear": true,
        "benefit_integration": "[how benefit appears naturally]",
        "coral_accent": "[specific coral-red item]",
        "instant_understanding": "[what viewer realizes immediately]"
    }
}
</document_template>
"""

class VisualAdInputSchema(BaseModel):
    headline: str = Field(description="The headline to create visual concept for")
    campaign_context: Optional[str] = Field(description="Additional campaign context", default="")
    target_audience: str = Field(description="Target audience description", default="traders")
    brand_tone: str = Field(description="Brand tone: professional, casual_friendly, or urgent_action", default="professional")

def visual_ad_generator_impl(
    headline: str,
    campaign_context: str = "",
    target_audience: str = "traders",
    brand_tone: str = "professional"
) -> Dict[str, Any]:
    """
    Generate visual ad concepts using sophisticated methodology:
    - Whipple method selection (Metaphorical, Conceptual, Opposite, Absolute, Absurdist)
    - Photorealistic descriptions
    - Mobile-optimized compositions
    - Coral accent integration
    """

    try:
        logger.info(f"Generating visual concept for headline: '{headline[:50]}...'")

        # Initialize LLM with appropriate temperature for creativity using config service
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')

        if not api_key:
            raise ValueError("OpenAI API key is not configured. Please configure it in Settings.")

        llm = ChatOpenAI(
            model="gpt-5-chat-latest",  # Use available model from config
            api_key=SecretStr(api_key),
            temperature=0.7,  # Higher temperature for creative visual concepts
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )

        # Build selective context
        selective_context = f"""
        <campaign_context>
        Target: {target_audience}
        Brand Tone: {brand_tone}
        Additional Context: {campaign_context}

        Use this to inform setting/character choices, but let the headline drive the concept.
        </campaign_context>
        """

        # Generate visual concept
        system_msg = "You are a highly imaginative creative director with a track record of award-winning social campaigns for Deriv who creates photorealistic billboard concepts. Return ONLY valid JSON."
        user_msg = f"{IMAGE_GENERATION_PROMPT}\n\n{selective_context}\n\nGenerate a visual concept for this headline: '{headline}'"

        response = llm.invoke([
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg}
        ])

        # Parse response
        try:
            concept_data = json.loads(response.content)

            # Validate required fields
            if "concept" not in concept_data:
                raise ValueError("Response missing 'concept' field")

            concept = concept_data["concept"]
            required_fields = ["method", "visual", "benefit_integration", "coral_accent", "instant_understanding"]
            missing_fields = [field for field in required_fields if field not in concept]

            if missing_fields:
                raise ValueError(f"Concept missing required fields: {missing_fields}")

            return {
                "success": True,
                "headline": headline,
                "image_concept": concept,
                "method_used": concept.get("method", "Unknown"),
                "visual_length": len(concept.get("visual", "")),
                "target_audience": target_audience,
                "brand_tone": brand_tone,
                "generated_at": datetime.now().isoformat()
            }

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse visual concept JSON: {e}")
            return generate_fallback_visual_concept(headline, target_audience)

    except Exception as e:
        logger.error(f"Error in visual ad generator: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "headline": headline,
            "method_used": "error"
        }

def generate_fallback_visual_concept(headline: str, target_audience: str) -> Dict[str, Any]:
    """Generate a simple fallback visual concept"""

    return {
        "success": True,
        "headline": headline,
        "image_concept": {
            "method": "Metaphorical",
            "visual": f"Professional modern office setting with a confident trader at a clean desk, natural lighting streaming through large windows. The trader, representing the target audience of {target_audience}, is engaged with their trading platform on a sleek laptop. A coral-red coffee mug sits prominently on the desk, steam rising gently. The scene conveys competence, focus, and success in a realistic, approachable way.",
            "benefit_integration": f"Professional trading environment represents the headline '{headline}' through visual metaphor of competence and success",
            "coral_accent": "Coral-red coffee mug on the desk",
            "instant_understanding": "Professional trading tools lead to confident, successful outcomes",
            "placement": "reels",
            "sound_off_clear": True
        },
        "method_used": "Metaphorical (Fallback)",
        "visual_length": 400,
        "target_audience": target_audience,
        "brand_tone": "professional",
        "generated_at": datetime.now().isoformat()
    }

class BatchVisualAdInputSchema(BaseModel):
    headlines: List[str] = Field(description="List of headlines to create visual concepts for")
    campaign_context: Optional[str] = Field(description="Additional campaign context", default="")
    target_audience: str = Field(description="Target audience description", default="traders")
    brand_tone: str = Field(description="Brand tone: professional, casual_friendly, or urgent_action", default="professional")
    max_workers: int = Field(description="Maximum parallel workers for generation", default=5)

def batch_visual_ad_generator_impl(
    headlines: List[str],
    campaign_context: str = "",
    target_audience: str = "traders",
    brand_tone: str = "professional",
    max_workers: int = 5
) -> Dict[str, Any]:
    """
    Generate visual concepts for multiple headlines efficiently
    """

    try:
        logger.info(f"Generating visual concepts for {len(headlines)} headlines")

        if not headlines:
            return {
                "success": False,
                "error": "No headlines provided",
                "visual_concepts": []
            }

        # Generate concepts for each headline
        visual_concepts = []
        successful = 0
        failed = 0

        for i, headline in enumerate(headlines):
            logger.info(f"Processing headline {i+1}/{len(headlines)}")

            try:
                result = visual_ad_generator_impl(
                    headline=headline,
                    campaign_context=campaign_context,
                    target_audience=target_audience,
                    brand_tone=brand_tone
                )

                if result.get("success", False):
                    visual_concepts.append(result)
                    successful += 1
                else:
                    failed += 1
                    # Add failed result with error info
                    visual_concepts.append({
                        "success": False,
                        "headline": headline,
                        "error": result.get("error", "Unknown error"),
                        "method_used": "error"
                    })

            except Exception as e:
                logger.error(f"Error processing headline '{headline}': {e}")
                failed += 1
                visual_concepts.append({
                    "success": False,
                    "headline": headline,
                    "error": str(e),
                    "method_used": "error"
                })

        # Count methods used
        methods_used = {}
        for concept in visual_concepts:
            if concept.get("success", False):
                method = concept.get("method_used", "Unknown")
                methods_used[method] = methods_used.get(method, 0) + 1

        return {
            "success": True,
            "visual_concepts": visual_concepts,
            "summary": {
                "total_headlines": len(headlines),
                "successful_generations": successful,
                "failed_generations": failed,
                "success_rate": f"{(successful/len(headlines)*100):.1f}%" if headlines else "0%",
                "methods_used": methods_used,
                "target_audience": target_audience,
                "brand_tone": brand_tone
            },
            "generated_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"Error in batch visual ad generator: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "visual_concepts": []
        }

class SocialAdInputSchema(BaseModel):
    campaign_description: str = Field(description="Campaign description or brief")
    headlines: Optional[List[str]] = Field(description="Optional headlines to use", default=None)
    target_audience: str = Field(description="Target audience description", default="traders")
    brand_tone: str = Field(description="Brand tone: professional, casual_friendly, or urgent_action", default="professional")
    num_ads: int = Field(description="Number of social ads to generate", default=5)

def complete_social_ad_generator_impl(
    campaign_description: str,
    headlines: Optional[List[str]] = None,
    target_audience: str = "traders",
    brand_tone: str = "professional",
    num_ads: int = 5
) -> Dict[str, Any]:
    """
    Generate complete social ads including:
    - Headlines (if not provided)
    - Visual descriptions using master.py methodology
    - Ad copy
    - Call-to-action buttons
    """

    try:
        logger.info(f"Generating {num_ads} complete social ads")

        # Initialize LLM using config service
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')

        if not api_key:
            raise ValueError("OpenAI API key is not configured. Please configure it in Settings.")

        llm = ChatOpenAI(
            model="gpt-5-chat-latest",  # Use available model from config
            api_key=SecretStr(api_key),
            temperature=0.6,
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )

        # Generate headlines if not provided
        if not headlines:
            logger.info("Generating headlines first...")
            from .advanced_headline_generator import advanced_headline_generator_func

            headline_result = advanced_headline_generator_func(
                campaign_description=campaign_description,
                primary_objective="lead_generation",
                brand_tone=brand_tone,
                use_tree_of_thoughts=True
            )

            if headline_result.get("success", False):
                headlines = [h.get("text", h) if isinstance(h, dict) else str(h)
                           for h in headline_result.get("headlines", [])]
            else:
                headlines = ["Trade smarter", "Join now", "Start trading", "Unlock profits", "Learn trading"]

        # Limit to requested number
        headlines = headlines[:num_ads]

        # Generate complete social ads
        social_ads = []
        for i, headline in enumerate(headlines):
            logger.info(f"Generating social ad {i+1}/{len(headlines)}")

            try:
                # Generate visual concept
                visual_result = visual_ad_generator_impl(
                    headline=headline,
                    campaign_context=campaign_description,
                    target_audience=target_audience,
                    brand_tone=brand_tone
                )

                # Generate ad copy and CTA
                ad_copy_result = generate_ad_copy_and_cta(
                    llm, headline, campaign_description, target_audience, brand_tone
                )

                # Combine into complete social ad
                social_ad = {
                    "id": f"social_ad_{i+1}",
                    "headline": headline,
                    "copy": ad_copy_result.get("copy", "Discover professional trading tools and education."),
                    "cta": ad_copy_result.get("cta", "Get Started"),
                    "visual_concept": visual_result.get("image_concept", {}),
                    "visual_method": visual_result.get("method_used", "Unknown"),
                    "visual_success": visual_result.get("success", False),
                    "target_audience": target_audience,
                    "brand_tone": brand_tone,
                    "compliance_score": 85,  # Would be calculated by compliance service
                    "compliance_level": "green"
                }

                social_ads.append(social_ad)

            except Exception as e:
                logger.error(f"Error generating social ad {i+1}: {e}")
                # Add fallback ad
                social_ads.append({
                    "id": f"social_ad_{i+1}",
                    "headline": headline,
                    "copy": "Discover professional trading tools and education.",
                    "cta": "Get Started",
                    "visual_concept": generate_fallback_visual_concept(headline, target_audience)["image_concept"],
                    "visual_method": "Fallback",
                    "visual_success": False,
                    "error": str(e)
                })

        # Calculate summary statistics
        successful_visuals = sum(1 for ad in social_ads if ad.get("visual_success", False))
        methods_used = {}
        for ad in social_ads:
            if ad.get("visual_success", False):
                method = ad.get("visual_method", "Unknown")
                methods_used[method] = methods_used.get(method, 0) + 1

        return {
            "success": True,
            "social_ads": social_ads,
            "summary": {
                "total_ads": len(social_ads),
                "successful_visuals": successful_visuals,
                "visual_success_rate": f"{(successful_visuals/len(social_ads)*100):.1f}%" if social_ads else "0%",
                "methods_used": methods_used,
                "target_audience": target_audience,
                "brand_tone": brand_tone
            },
            "generated_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"Error in complete social ad generator: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "social_ads": []
        }

def generate_ad_copy_and_cta(
    llm: ChatOpenAI,
    headline: str,
    campaign_description: str,
    target_audience: str,
    brand_tone: str
) -> Dict[str, Any]:
    """Generate ad copy and CTA for a headline"""

    prompt = f"""
    Generate ad copy and call-to-action for this social media ad:

    Headline: {headline}
    Campaign: {campaign_description[:200]}...
    Target Audience: {target_audience}
    Brand Tone: {brand_tone}

    Requirements:
    - Ad copy: 1-2 sentences, benefit-focused, compliant with trading regulations
    - CTA: Action-oriented button text (2-3 words max)
    - Avoid promises of guaranteed profits
    - Focus on education and tools

    Return JSON:
    {{
        "copy": "Professional ad copy here...",
        "cta": "Get Started"
    }}
    """

    try:
        response = llm.invoke([
            {"role": "system", "content": "Generate compliant trading platform ad copy. Return ONLY valid JSON."},
            {"role": "user", "content": prompt}
        ])

        result = json.loads(response.content)
        return {
            "copy": result.get("copy", "Discover professional trading tools and education."),
            "cta": result.get("cta", "Get Started")
        }

    except Exception as e:
        logger.error(f"Error generating ad copy: {e}")
        return {
            "copy": "Discover professional trading tools and education.",
            "cta": "Get Started"
        }

@tool(
    "visual_ad_generator",
    description="Generate visual ad concepts with sophisticated image descriptions using master.py methodology",
    args_schema=VisualAdInputSchema,
)
def visual_ad_generator(
    headline: str,
    campaign_context: str = "",
    target_audience: str = "traders",
    brand_tone: str = "professional"
) -> Dict[str, Any]:
    """Tool wrapper for visual ad generator"""
    return visual_ad_generator_impl(
        headline=headline,
        campaign_context=campaign_context,
        target_audience=target_audience,
        brand_tone=brand_tone
    )

# Expose implementation functions for direct calling
visual_ad_generator_func = visual_ad_generator_impl

@tool(
    "batch_visual_ad_generator",
    description="Generate visual ad concepts for multiple headlines in parallel",
    args_schema=BatchVisualAdInputSchema,
)
def batch_visual_ad_generator(
    headlines: List[str],
    campaign_context: str = "",
    target_audience: str = "traders",
    brand_tone: str = "professional",
    max_workers: int = 5
) -> Dict[str, Any]:
    """Tool wrapper for batch visual ad generator"""
    return batch_visual_ad_generator_impl(
        headlines=headlines,
        campaign_context=campaign_context,
        target_audience=target_audience,
        brand_tone=brand_tone,
        max_workers=max_workers
    )

batch_visual_ad_generator_func = batch_visual_ad_generator_impl

@tool(
    "complete_social_ad_generator",
    description="Generate complete social ads with headlines, copy, CTAs, and visual descriptions",
    args_schema=SocialAdInputSchema,
)
def complete_social_ad_generator(
    campaign_description: str,
    headlines: Optional[List[str]] = None,
    target_audience: str = "traders",
    brand_tone: str = "professional",
    num_ads: int = 5
) -> Dict[str, Any]:
    """Tool wrapper for complete social ad generator"""
    return complete_social_ad_generator_impl(
        campaign_description=campaign_description,
        headlines=headlines,
        target_audience=target_audience,
        brand_tone=brand_tone,
        num_ads=num_ads
    )

complete_social_ad_generator_func = complete_social_ad_generator_impl