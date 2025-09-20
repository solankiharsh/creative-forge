"""
Visual Description Generator Tool
Uses sophisticated Whipple methodology from master.py to generate visual descriptions
"""

from pydantic import BaseModel, Field, SecretStr
from typing import Optional, Dict, Any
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

STEP 1.5: ABSURDIST TRIGGER DETECTION
Check if headline contains these trigger patterns:
- "Zero effort" / "No effort" → Show ultimate laziness (sloth, sleeping)
- "Anyone can" / "Everyone can" → Show literally ANYONE (animals, babies)
- "Autopilot" / "Automatic" → Show no human involvement needed
- "Set and forget" → Show forgotten/dusty but still working
- "So easy" / "Simple" / "Effortless" → Push to absurd extremes
- "Same results" / "Same profit" → Show unlikely subjects achieving same
- "While you sleep" / "In your sleep" → Show literally sleeping
- Superlatives about ease: "easiest", "simplest" → Maximum absurdity

If ANY of these patterns detected → STRONGLY CONSIDER Absurdist Take

STEP 2: CONTEXTUAL METHOD SELECTION
Instead of keyword triggers, choose based on MEANING:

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

STEP 3: PLAUSIBILITY CHECK
Before confirming method:
- Could this happen in real life?
- Would viewers instantly understand?
- Does it feel relatable, not alien?
If NO → Default to METAPHORICAL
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
   - Houseplant earning returns = zero effort needed (phone propped, profits shown)
   - Rule: Stage unlikely subjects AS ACTUAL TRADERS with visible success
   - CRITICAL: Must be photographically convincing and naturally believable despite being absurd
</whipple_methods>

<metaphor_grounding_rule>
EVERY metaphor must have a LOGICAL BRIDGE to trading:

Formula: [Metaphor] because [Trading Connection]

Examples:
"Top the ranks" → Runners racing up stairs BECAUSE traders compete for leaderboard positions
"Risk-free" → Kids in bumper cars BECAUSE demo accounts let you practice without real loss
"Market buzzing" → Busy morning café BECAUSE that's where traders check morning markets

The metaphor should make traders think: "Yes, that's exactly what it feels like!"
</metaphor_grounding_rule>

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

class VisualDescriptionInputSchema(BaseModel):
    concept: str = Field(description="Big idea concept name")
    headline: str = Field(description="Generated headline text")
    concept_message: str = Field(description="Core message from big idea", default="")
    emotional_impact: str = Field(description="Intended emotional impact", default="")

def visual_description_generator_impl(
    product_name: str,
    core_concept: str,
    risk_as_benefit: str,
    competitive_advantages: list,
    target_audience: list,
    brand_voice: str,
    headline: str = "",
    concept_message: str = ""
) -> Dict[str, Any]:
    """
    Generate product-specific visual descriptions that clearly represent the product.
    Uses product-specific visual metaphors to convey what the product is and how it works.
    """
    
    try:
        logger.info(f"Generating visual description for product: {product_name}, concept: {core_concept}")
        
        # Get OpenAI configuration
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')
        
        if not api_key:
            raise ValueError("OpenAI API key is not configured")
        
        # Product-specific visual metaphors
        PRODUCT_VISUAL_METAPHORS = {
            "CFDs": {
                "leverage": "Small lever moving large object, see-saw balance",
                "risk_control": "Safety net, shield, or protective barrier",
                "flexibility": "Multiple paths, crossroads, or choice options",
                "balance": "Scale, see-saw, or balance beam showing risk/reward",
                "diversity": "Multiple charts, graphs, or asset representations",
                "control": "Steering wheel, control panel, or dashboard"
            },
            "Digital Options": {
                "binary_choice": "Clear up/down arrows, yes/no buttons, or binary switches",
                "simplicity": "Simple interface, clean design, minimal elements",
                "time_pressure": "Clock, countdown timer, or hourglass",
                "fixed_payout": "Money bag, reward box, or guaranteed outcome",
                "prediction": "Crystal ball, target, or prediction interface",
                "decision": "Fork in road, choice point, or decision tree"
            },
            "Turbos": {
                "acceleration": "Rocket, speed lines, or turbo symbols",
                "barrier": "Wall, line to cross, or breakthrough point",
                "momentum": "Moving objects, directional arrows, or flow",
                "boost": "Lightning bolt, power surge, or energy burst",
                "movement": "Dynamic motion, speed, or velocity",
                "breakthrough": "Breaking through barrier, explosion, or release"
            }
        }
        
        # Get product-specific metaphors
        product_metaphors = PRODUCT_VISUAL_METAPHORS.get(product_name, {})
            
        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=SecretStr(api_key),
            temperature=0.8,  # High creativity for visual concepts
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )
        
        system_prompt = f"""
        You are a highly imaginative creative director specializing in product-specific visual metaphors for financial trading products.
        
        {IMAGE_GENERATION_PROMPT}
        
        Your task is to create a visual concept that clearly represents the {product_name} product and makes viewers understand what it is and how it works.
        Use product-specific visual metaphors to convey the product's unique characteristics.
        """
        
        # Build product-specific context
        context_info = f"""
        PRODUCT: {product_name}
        CORE CONCEPT: {core_concept}
        RISK AS BENEFIT: {risk_as_benefit}
        COMPETITIVE ADVANTAGES: {', '.join(competitive_advantages)}
        TARGET AUDIENCE: {', '.join(target_audience)}
        BRAND VOICE: {brand_voice}
        """
        
        if headline:
            context_info += f"\nHEADLINE: {headline}"
        if concept_message:
            context_info += f"\nCONCEPT MESSAGE: {concept_message}"
        
        user_prompt = f"""
        Create a product-specific visual description for {product_name} that clearly represents what the product is and how it works:
        
        {context_info}
        
        PRODUCT-SPECIFIC VISUAL METAPHORS TO USE:
        {product_metaphors}
        
        REQUIREMENTS:
        1. Use product-specific visual metaphors that immediately convey what {product_name} is
        2. Create a 100-150 word photorealistic description
        3. Include coral-red (#FF444F) accent naturally
        4. Ensure 0.8-second thumb-stop appeal
        5. Make it screenshot-worthy and shareable
        6. Focus on product visualization, not generic trading concepts
        7. The image should explain the product visually
        
        VISUAL APPROACH:
        - Push beyond obvious finance imagery
        - Create unexpected human moments
        - Object must BE the benefit, not symbolize it
        - Make traders think: "Yes, that's exactly what it feels like!"
        
        Return the JSON exactly as specified in the template:
        """
        
        response = llm.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        
        # Parse the JSON response
        import re
        content = response.content.strip()
        
        # Clean up the response if it has markdown formatting
        if content.startswith('```json'):
            content = content[7:]
        if content.endswith('```'):
            content = content[:-3]
        if content.startswith('```'):
            content = content[3:]
        content = content.strip()
        
        result = json.loads(content)
        
        # Extract the visual description
        visual_description = result.get("concept", {}).get("visual", "")
        method = result.get("concept", {}).get("method", "Metaphorical")
        benefit_integration = result.get("concept", {}).get("benefit_integration", "")
        coral_accent = result.get("concept", {}).get("coral_accent", "")
        instant_understanding = result.get("concept", {}).get("instant_understanding", "")
        
        if not visual_description or len(visual_description) < 50:
            raise ValueError("Generated visual description is too short or empty")
            
        return {
            "success": True,
            "visual_description": visual_description,
            "method": method,
            "benefit_integration": benefit_integration,
            "coral_accent": coral_accent,
            "instant_understanding": instant_understanding,
            "full_concept": result.get("concept", {}),
            "metadata": {
                "concept": core_concept,
                "headline": headline,
                "description_length": len(visual_description),
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse visual description JSON: {e}")
        # Fallback to basic visual description
        fallback_description = f"Professional scene showing {core_concept} in action. {headline} comes to life through compelling visual metaphor. Modern, aspirational setting with coral-red accent item. Natural lighting emphasizes the emotional impact of {emotional_impact or 'confidence and success'}."
        
        return {
            "success": False,
            "error": f"JSON parsing failed: {str(e)}",
            "visual_description": fallback_description,
            "method": "Fallback",
            "benefit_integration": "Direct visual representation",
            "coral_accent": "Coral-red accent item",
            "instant_understanding": "Clear visual benefit"
        }
        
    except Exception as e:
        logger.error(f"Error generating visual description: {str(e)}")
        # Fallback to basic visual description
        fallback_description = f"Professional scene depicting {core_concept}. Visual representation of {headline} with clean, modern aesthetic. Photorealistic composition with coral-red accent element. Designed for immediate understanding and social media sharing."
        
        return {
            "success": False,
            "error": str(e),
            "visual_description": fallback_description,
            "method": "Fallback",
            "benefit_integration": "Basic visual concept",
            "coral_accent": "Coral-red element",
            "instant_understanding": "Clear visual message"
        }

@tool(
    "visual_description_generator",
    description="Generate sophisticated visual descriptions using Whipple methodology from master.py based on concept and headline",
    args_schema=VisualDescriptionInputSchema,
)
def visual_description_generator(
    concept: str,
    headline: str,
    concept_message: str = "",
    emotional_impact: str = ""
) -> Dict[str, Any]:
    """Tool wrapper for visual description generator"""
    return visual_description_generator_impl(
        concept=concept,
        headline=headline,
        concept_message=concept_message,
        emotional_impact=emotional_impact
    )

# Expose implementation function for direct calling
visual_description_generator_func = visual_description_generator_impl 