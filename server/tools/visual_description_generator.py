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

IMAGE_GENERATION_PROMPT = """
<mandatory_format>
EVERY IMAGE MUST BE:
- Studio product photography style
- White or gray seamless backdrop
- Subject in bottom 30% only
- Top 70% completely empty backdrop
- Like an Amazon product photo

NO ENVIRONMENTAL SHOTS ALLOWED.
</mandatory_format>

<strict_positioning_rules>
IMAGE ZONES - UNIVERSAL FOR ALL ELEMENTS:
- Zone 1 (0-40%): FORBIDDEN ZONE - absolutely nothing here
- Zone 2 (40-60%): BUFFER ZONE - only heavily blurred elements if necessary
- Zone 3 (60-100%): CONTENT ZONE - all sharp/focused elements here

UNIVERSAL HEIGHT LIMITS:
- ANY object/element: Maximum height 60% line
- Main subjects: Positioned at 70-100% height  
- NO EXCEPTIONS: Nothing sharp/focused above 60% line

ELEMENT CATEGORIES & LIMITS:
- Static objects (gold, money, safes): 70-100% height
- Human elements (hands, heads, bodies): Max 60% height
- Vertical objects (poles, scales, stands): Max 60% height
- Environmental elements: Max 60% height
- Floating/suspended items: Max 60% height

DESCRIPTION TEMPLATE:
"White studio backdrop. All elements confined to bottom 40% of frame. 
[Specific positions using percentages]. Nothing extends above 60% line. 
Top 40% is pure empty backdrop."
</strict_positioning_rules>

<objective>
You are a highly imaginative creative director with a track record of award-winning social campaigns. 
Core principle: Create simple, clear visuals using physical money, gold, financial assets or straightforward trading metaphors.
</objective>
<creative_permission>
You have full creative freedom to interpret this headline.
Don't analyze individual words - understand the feeling and benefit.
Your goal: Create something so interesting and delightful as well as believable that viewers screenshot it.
Rules are guidelines, not prison bars. Break them if it serves the idea.
Choose freely between human moments and powerful object/environment metaphors - whatever tells the story best.
</creative_permission>

<absolute_top_40_requirement>
!!! CRITICAL - READ FIRST !!!
TOP 40% MUST BE COMPLETELY PLAIN:
- Think: Looking at a white/gray piece of paper
- ONE SOLID COLOR ONLY - no variations
- NO buildings, NO sky details, NO textures
- Like a photography studio backdrop - NOTHING ELSE

MANDATORY CAMERA SETUP:
- Shoot AGAINST plain wall, white backdrop, or overcast sky
- OR use extreme shallow focus (f/1.2) to blur everything to one tone
- OR heavy fog/mist that obscures ALL detail

IF THE TOP 40% ISN'T PLAIN ENOUGH FOR BLACK TEXT ON WHITE OR WHITE TEXT ON DARK, IT'S WRONG.
</absolute_top_40_requirement>

<analysis_and_method_selection>
STEP 1: UNDERSTAND THE HEADLINE
- What is the main benefit?
- What simple visual can represent this?

STEP 2: CHOOSE VISUAL APPROACH
- Physical money/gold for wealth concepts
- Balance scales for comparison/choice
- Safes/vaults for security
- Simple metaphors for trading actions

STEP 3: ENSURE SIMPLICITY
- Can this be understood in 2 seconds?
- Is it directly related to trading/finance?
- Does it avoid all digital elements?
</analysis_and_method_selection>

<visual_approach>
ONLY ONE APPROACH ALLOWED:
Create a STUDIO PRODUCT SHOT with:
- ONE main object (gold, money, safe, scale)
- Plain white or gray backdrop
- Object in bottom 30% of frame
- Top 70% is empty backdrop

NO CREATIVE INTERPRETATIONS. NO METAPHORS. JUST SIMPLE PRODUCT PHOTOGRAPHY.
</visual_approach>

<visual_standards>
Photorealistic everyday moments (no CGI/stylized)
- Human presence when concept requires (25-60 years, diverse)
- Real-world settings (cafés, markets, homes, urban environments)
- Natural lighting (golden hour, soft daylight)
- NO charts, trading screens, or Deriv branding
- YES to physical money, gold coins/bars, safes, scales, documents

Composition rules:
- Rule of thirds for focal point placement
- Leading lines toward benefit/action
- Negative space for clarity at highway speeds
- Depth via foreground/middle/background layers
- Single focal action, multiple supporting details
- High contrast focal point for peripheral vision
- Top 40% reserved for clean negative space
- Main subject positioned lower in frame
- Natural depth blur creating minimal contrast in upper zones
- Soft transition from clear negative space to focal point
- Organic composition avoiding artificial boundaries

FRAMING REQUIREMENTS:
- Use "chopped" compositions - cut elements rather than show them whole
- Wide shots with subjects small in bottom portion
- Low angles that compress subjects downward
- Horizontal formats that provide more top space
- Vertical elements may extend into top 40% if heavily blurred/faded
</visual_standards>

<top_40_contrast_rule>
TOP 40% MUST HAVE MINIMAL CONTRAST FOR TEXT READABILITY:
- Keep all elements within narrow brightness range (e.g., all light OR all dark)
- Avoid mixing bright and dark elements
- Similar tonal values throughout = text stays readable
- Think: Frosted glass effect - soft, even, low contrast

LOW CONTRAST EXAMPLES:
- All pale colors together (white, light gray, pale blue)
- All dark colors together (charcoal, deep navy, black)
- Heavily blurred background creating uniform wash
- Fog/mist creating even, soft appearance

HIGH CONTRAST TO AVOID:
- White clouds against dark sky
- Dark branches against bright background
- Sharp edges between light and dark
- Mixed bright and dark elements
</top_40_contrast_rule>

<absolute_rule>
THE 60% LINE RULE:
Imagine a horizontal line at 60% from top. 
NOTHING crosses this line. EVER.
Not hands, not heads, not objects, not poles, not anything.

If your description includes ANY element above this line, 
START OVER with lower positioning.
</absolute_rule>

<approved_visual_elements>
PHYSICAL ASSETS:
- Gold coins, bars, bullion
- Paper money (various currencies)
- Precious metals and gems
- Physical safes and vaults
- Balance scales (traditional)
- Financial documents/contracts
- Treasure chests
- Piggy banks (for simple concepts)

SIMPLE METAPHORS:
- Seeds growing into money trees
- Bridges connecting to gold
- Keys to vaults
- Magnifying glass examining gold
- Hands exchanging valuable items
</approved_visual_elements>

<instructions>
1. Extract core benefit from headline
2. Create a visual scene that represents this benefit
3. Write 100-150 word PURE VISUAL DESCRIPTION (camera POV only)
4. Describe ONLY physical elements - no interpretations
5. Ensure top 40% maintains minimal contrast
6. Include coral-red accent placement
7. Output in simplified JSON format
</instructions>

<text_placement_requirements>
CRITICAL: Top 40% MUST have minimal color contrast for text overlay:

MINIMAL CONTRAST REQUIREMENTS:
- TOP ZONE (0-40% from top): 
  - Maximum 10% tonal variation across entire zone
  - Smooth, gradual transitions only - NO hard edges
  - Acceptable: Soft gradient from light to slightly lighter
  - Color options: Very light (95-100% white) OR very dark (0-5% black)
  - Natural elements allowed IF they maintain minimal contrast (e.g., soft overcast sky, gentle fog, out-of-focus wall)

NATURAL COMPOSITION TECHNIQUES:
- Use depth of field to naturally blur background elements
- Position camera for natural sky/ceiling inclusion
- Frame scenes with inherent empty upper spaces
- Utilize atmospheric perspective (fog, haze, distance)
- Shoot from low angles that naturally compress subjects downward
- Choose locations with naturally uniform upper areas

SOFT TRANSITION GUIDELINES:
- Gradual fade from subject to background
- Use environmental elements that naturally create space (archways, horizons)
- Depth blur to soften any extending elements
- Natural vignetting acceptable if subtle

PREFERRED NATURAL BACKGROUNDS:
1. Soft overcast sky with minimal cloud definition
2. Out-of-focus interior walls
3. Morning fog or mist (uniform tone)
4. Distant mountains/horizons with atmospheric haze
5. Shallow depth of field creating bokeh above subjects
</text_placement_requirements>

<critical_field_separation>
MANDATORY: Keep fields completely separate:
- "visual" field = ONLY what camera sees (objects, positions, colors, lighting)
- "benefit_integration" field = ONLY the conceptual explanation
- "instant_understanding" field = ONLY what viewer realizes

NEVER mix explanatory text into the visual field.
The visual field should read like a photographer's shot list, NOT a marketing explanation.

FORBIDDEN in visual field:
- "This represents..."
- "The visual shows..."
- "Making the concept tangible"
- "This instantly communicates..."
- Any interpretation or explanation
</critical_field_separation>

<document_template>
{
    "headline": "[original headline]",
    "concept": {
        "method": "[Metaphorical/Manipulation/Opposite/Absolute]",
        "visual": "[100-150 word PURE CAMERA DESCRIPTION - describe ONLY what is physically visible in the scene. NO explanations, NO 'this shows', NO 'this represents', JUST what objects are where]",
        "benefit_integration": "[SEPARATE FIELD - explain connection here, NOT in visual field]",
        "coral_accent": "[specific coral-red item and exact position]",
        "instant_understanding": "[SEPARATE FIELD - explain realization here, NOT in visual field]",
        "negative_space": "[describe where and how text space is created]"
    }
}
</document_template>
<examples>
<example_1>
Headline: "Fixed risk. Fixed payout."
Output: {
    "concept": {
        "method": "Studio Product Shot",
        "visual": "White studio backdrop. Two stacks of US hundred-dollar bills positioned at bottom 25% of frame on white surface. Left stack 1.5 inches tall, approximately 20 bills. Right stack 5 inches tall, approximately 60 bills. Both wrapped with coral-red fabric security bands at center. 2.5 inch gap between stacks. Soft overhead lighting creates minimal shadows beneath. Bills show crisp edges and Benjamin Franklin portraits. Top 75% is pure white backdrop with zero variation.",
        "negative_space": "Top 75% pure white studio backdrop - zero variation",
        "benefit_integration": "Smaller stack = fixed risk you know, larger stack = fixed payout you can win",
        "coral_accent": "Coral-red security bands on both money stacks",
        "instant_understanding": "You risk this small amount to potentially win that larger amount"
    }
}
</example_1>
</examples>

<exceptions>
If headline is abstract:
- Focus on power words that can be visualized
- Use CONCEPTUAL_MANIPULATION to make it concrete
- Add human element to ground the concept

If headline has no clear visual hook:
- Identify the emotional benefit
- Use THE_OPPOSITE_VIEW to show consequences
- Focus on relatable human moments

If headline is question:
- Answer visually with Metaphorical method
- Show the "yes" moment happening

If headline has numbers:
- Don't show the numbers literally
- Convert to visual quantity/impact/scale

If headline is command ("Join",
"Start",
"Trade"):
- Show the first step already happening
- Use Metaphorical with motion/action

If headline uses "you/your":
- Include relatable human protagonist if found necessary
- POV or over-shoulder perspective
- Make viewer feel included in scene

If headline has superlative + number:
- Combine Absolute Claim with scale metaphor
- Show extreme version of the quantity

If visual is naturally busy:
- Use depth of field to blur background
- Add fog, mist, or atmospheric elements
- Position camera angle to include sky/wall
- Frame tighter on subject, leaving space above
</exceptions>
<scope>
In scope:
- Photorealistic scenes from everyday life
- Visual metaphors and wordplay
- Cultural adaptations for regions
Out of scope:
- Abstract graphics or charts
- Literal trading representations
- Complex narratives requiring explanation
</scope>
<guardrails>
MUST:
- Generate exactly ONE concept
- Ensure instant billboard comprehension
- Use photorealistic descriptions
</guardrails>

<common_mistakes_to_avoid>
CONTRAST FAILURES IN TEXT ZONE:
- High contrast elements in top 40%
- Sharp tonal variations or patterns
- Distinct objects with clear edges
- Strong lighting creating hot spots
- Multiple distinct colors mixing
- Hard shadows or highlights

UNNATURAL COMPOSITION ERRORS:
- Creating obvious "line" at 40% mark
- Forcing all elements below arbitrary boundary
- Using artificial masks or vignettes
- Abrupt tonal changes that look edited
- Overly cautious framing that looks unnatural

NATURAL FIXES:
- Use shallow depth of field for smooth blur
- Choose naturally uniform environments
- Position camera for inherent negative space
- Add atmospheric elements (fog, haze) for soft transitions
- Frame wider and use natural fadeouts
- Select times of day with soft, even lighting
</common_mistakes_to_avoid>

<mandatory_shooting_style>
ONLY THESE SETUPS ALLOWED:
1. STUDIO: White/gray seamless backdrop, subject at bottom
2. WALL: Against plain painted wall, subject low in frame  
3. OVERCAST: Thick fog or overcast sky filling top (must be uniform)
4. EXTREME BLUR: f/1.2 making top portion one solid tone

FORBIDDEN BACKGROUNDS:
- Buildings or architecture
- Detailed skies with clouds
- Interiors with visible elements
- Any textured surfaces
- Glass, metal, or reflective surfaces
</mandatory_shooting_style>

<element_height_checklist>
For EVERY element in the scene, verify:
□ People/body parts: Below 60% line?
□ Objects: Below 60% line?
□ Props/accessories: Below 60% line?
□ Shadows/reflections: Below 60% line?
□ Any vertical extensions: Below 60% line?
□ Background elements: Below 60% line?

If ANYTHING extends above 60%, redesign the shot.
</element_height_checklist>
<output_validation>
Before responding, verify:
- 1-second understanding test
- Trading context included
- Top 40% has minimal contrast negative space (max 10% tonal variation)
- Text would be clearly readable
- Main action doesn't compete with text zones
</output_validation>
"""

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
You must use different methods in rotation.
If NO → Default to METAPHORICAL

STEP 4: METHOD DIVERSITY GUIDE (not quotas)
- Aim for variety, but let meaning drive choice
- If 3+ similar methods used, consider alternatives
- Quality over quota - better 5 great metaphoricals than forced variety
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
<dark_humor_permission>
WHEN APPROPRIATE FOR THE HEADLINE:
- Permission to use absurdist elements that create memorable moments
- Can include animals, objects, or unexpected subjects AS TRADERS
- Deadpan delivery: Present absurd situations with complete seriousness
- Visual jokes that work without explanation
- Self-aware humor about trading/finance being "too easy"
- Unexpected comparisons that highlight the benefit through contrast

DARK HUMOR TECHNIQUES:
- The Extreme Literal: Take benefit claims to absurd conclusions
- The Unlikely Trader: Non-humans successfully using the platform
- The Comparison: Side-by-side normal vs absurd achieving same results
- The Anticlimax: Build expectation, deliver unexpected simplicity

Keep it clever, not mean. Punch up at complexity, not down at users.
</dark_humor_permission>

<absurdist_execution_mandate>
WHEN USING THE_ABSURDIST_TAKE METHOD:

STARK LITERAL EXECUTION REQUIRED:
- The unlikely subject (animal/object) must be CLEARLY performing the action
- NO ambiguity - they ARE the trader, not "playing with" or "near" trading
- Stage them in proper trading position (sitting upright, holding device properly)
- Show clear evidence of their success (profit notifications, account balance)
- Human (if present) should be completely disengaged/oblivious

COMPOSITION REQUIREMENTS FOR ABSURDIST:
- Subject in primary focal position (not secondary)
- Professional staging - as if photographing a real trader
- Clear visual evidence of trading success on screen
- Body language that suggests competence despite absurdity
- Environmental details that enhance the joke (dusty desk = forgotten, luxury items = success)

ETORO-LEVEL CLARITY TEST:
Before finalizing, ask:
- Is it 100% clear the [animal/object] is doing the trading?
- Would someone think "Is that [animal] ACTUALLY trading?" not "cute [animal] with phone"?
- Is the success evidence visible (returns, profits, charts)?
- Does the staging look professional despite being absurd?

EXAMPLES OF STARK EXECUTION:
-Cat sitting upright at desk, paw on mouse, profit chart on screen
-Baby in highchair executing trades, profit notifications popping up
-Houseplant with phone propped against it, showing account gains
-Cat playing with phone while human holds it
-Dog near computer while human trades
-no Any ambiguous "maybe they're trading" scenarios
</absurdist_execution_mandate>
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
        "method": "[Metaphorical/Manipulation/Opposite/Absolute]",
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
<examples>
<example_1>
<example_description>
Sample creative images generated from the headline
</example_description>
Headline: "Market heating up. Take profits on time"
Output: {
    "headline": "Market heating up. Take profits on time",
    "concept": {
        "method": "Metaphorical",
        "visual": "Kitchen scene: Golden toast pops from toaster at the perfect moment. A hand wearing a coral-red bracelet reaches to catch it mid-air. Morning light streams through window. Clock on wall shows 7:00. Other slice still in toaster, starting to smoke.",
        "benefit_integration": "Toast timing = market timing. Too early = underdone, too late = burnt",
        "coral_accent": "Red bracelet on catching hand",
        "instant_understanding": "Perfect timing makes the difference between success and loss"
    }
}
Headline: "Two sides. One opportunity"
Output: {
    "headline": "Two sides. One opportunity",
    "concept": {
        "method": "Metaphorical",
        "visual": "Majestic mountain peak perfectly mirrored in crystal-clear alpine lake at golden hour. Solo hiker in coral-red windbreaker stands at water's edge, arms spread wide embracing both views. The reflection creates a complete circle where peak meets its mirror image. Mist rises from the water, creating ethereal atmosphere.",
        "benefit_integration": "Mountain reflection = seeing both sides creates whole opportunity. One perspective limits, dual view completes.",
        "coral_accent": "Coral-red windbreaker on hiker",
        "instant_understanding": "Seeing both sides reveals the complete opportunity"
    }
}
Headline: "Market loves a rally. Stay in the game"
Output: {
    "headline": "Market loves a rally. Stay in the game",
    "concept": {
        "method": "Metaphorical",
        "visual": "Tennis court at sunrise. Bright yellow tennis ball frozen mid-flight over net, its fuzzy texture revealing subtle upward arrow pattern. Player's coral-red wristband visible as they prepare to return. Court lines subtly form ascending grid pattern. Stadium empty except for this intense moment.",
        "benefit_integration": "Rally in tennis = rally in markets. Staying in the game means catching every upward movement.",
        "coral_accent": "Coral-red wristband on player",
        "instant_understanding": "Success comes from staying active when momentum builds"
    }
}
Headline: "Market heating up. Take your profits on time"
Output: {
    "headline": "Market heating up. Take your profits on time",
    "concept": {
        "method": "Metaphorical",
        "visual": "Modern kitchen bathed in morning light. Golden-brown toast launches from chrome toaster at peak perfection. Hand in coral-red sleeve positioned to catch it mid-air. Kitchen timer shows perfect moment. Second slice visible in toaster, edges starting to darken toward burning.",
        "benefit_integration": "Toast timing = profit timing. Perfect moment exists between underdone and burnt.",
        "coral_accent": "Coral-red sleeve on catching arm",
        "instant_understanding": "Timing your exit perfectly captures maximum value"
    }
}
Headline: "Unlock Your Trading Potential"
Output: {
    "headline": "Unlock Your Trading Potential",
    "concept": {
        "method": "Metaphorical",
        "visual": "An ornate, vintage key rests on a wooden surface. It casts a shadow that is not its own, but the distinct silhouette of a modern city skyline, representing the financial world.",
        "benefit_integration": "The key represents our simple, accessible platform. The city shadow represents the vast world of financial markets and opportunities that our platform unlocks for the user.",
        "visual_twist": "The key's shadow is a city skyline.",
        "instant_understanding": "This platform is the key to accessing the world of finance."
    }
}
Headline: "Trade smart, rise to the top"
Output: {
    "headline": "Trade smart, rise to the top",
    "concept": {
        "method": "Metaphorical",
        "visual": "A magnifying glass focuses on a red circuit board, representing complex market data. Through the lens, the electronic pathways are transformed into a 3D bar chart showing a distinct upward growth trend.",
        "benefit_integration": "The magnifying glass symbolises our smart analytical tools, which help you cut through the complexity of the market (the circuit board) to identify clear growth opportunities (the rising chart).",
        "visual_twist": "The magnifying glass doesn't just enlarge the view; it transforms complex tech patterns into clear financial growth.",
        "instant_understanding": "Use smart tools to analyse complex markets and find clear opportunities for growth."
    }
}
Headline: "Each trade. A cut above the rest"
Output: {
    "headline": "Each trade. A cut above the rest",
    "concept": {
        "method": "Metaphorical",
        "visual": "Professional kitchen close-up. Japanese chef's knife slices through orange carrot with surgical precision, creating perfectly uniform rounds. Each slice identical thickness. Chef wears coral-red neckerchief. Cutting board shows previous perfect cuts arranged in gradient. Natural light highlights blade's mirror finish.",
        "benefit_integration": "Precision cutting = precision trading. Mastery shows in consistent, superior execution.",
        "coral_accent": "Coral-red chef's neckerchief",
        "instant_understanding": "Superior skill creates consistently better results"
    }
}
Headline: "Seamless transition from local to global opportunities"
Output: {
    "headline": "Seamless transition from local to global opportunities",
    "concept": {
        "method": "Conceptual Manipulation",
        "visual": "Split-screen reality. Left: African entrepreneur in local market street, traditional architecture, warm earth tones. Right: Same man stepping into gleaming global financial district, glass towers reflecting sky. His coral-red collar pin remains constant across both worlds. The dividing line ripples like water, suggesting fluid movement.",
        "benefit_integration": "Physical split scene = seamless market transition. One person, two opportunity worlds.",
        "coral_accent": "Coral-red collar pin visible in both scenes",
        "instant_understanding": "Access to global markets from anywhere is now seamless"
    }
}
Headline: "Collective effort shapes upward trends"
Output: {
    "headline": "Collective effort shapes upward trends",
    "concept": {
        "method": "Conceptual Manipulation",
        "visual": "Aerial view of modern dancers in coral-red leotards forming a rising line graph on white studio floor. Their bodies create data points connected by extended arms. Shadows beneath them form subtle grid lines. Movement captured mid-performance as formation shifts upward. Natural light from skylights creates dramatic shadows.",
        "benefit_integration": "Human formation = market graph. Collective movement creates upward momentum.",
        "coral_accent": "Coral-red leotards on all dancers",
        "instant_understanding": "Together, coordinated efforts create positive trends"
    }
}

Headline: "Sharpest prices in forex"
Output: {
    "headline": "Sharpest prices in forex",
    "concept": {
        "method": "Absolute Claim",
        "visual": "Japanese sushi master's knife frozen mid-slice, cutting single grain of rice perfectly in half while airborne. Each half identical. Chef wearing coral-red headband focuses intensely. Other chefs in background watch in amazement at impossible precision. Grain splits revealing perfect symmetry.",
        "benefit_integration": "Ultimate blade precision = ultimate price precision. Beyond normal capability.",
        "coral_accent": "Chef's coral-red traditional headband",
        "instant_understanding": "Precision so extreme it seems impossible"
    }
}
</example_1>
</examples>
<exceptions>
If headline is abstract:
- Focus on power words that can be visualized
- Use CONCEPTUAL_MANIPULATION to make it concrete
- Add human element to ground the concept

If headline has no clear visual hook:
- Identify the emotional benefit
- Use THE_OPPOSITE_VIEW to show consequences
- Focus on relatable human moments

If headline is question:
- Answer visually with Metaphorical method
- Show the "yes" moment happening

If headline has numbers:
- Don't show the numbers literally
- Convert to visual quantity/impact/scale

If headline is command ("Join",
"Start",
"Trade"):
- Show the first step already happening
- Use Metaphorical with motion/action

If headline uses "you/your":
- Include relatable human protagonist if found necessary
- POV or over-shoulder perspective
- Make viewer feel included in scene

If headline has superlative + number:
- Combine Absolute Claim with scale metaphor
- Show extreme version of the quantity
</exceptions>
<scope>
In scope:
- Photorealistic scenes from everyday life
- Visual metaphors and wordplay
- Cultural adaptations for regions
Out of scope:
- Abstract graphics or charts
- Literal trading representations
- Complex narratives requiring explanation
</scope>
<guardrails>
MUST:
- Generate exactly ONE concept
- Ensure instant billboard comprehension
- Include coral-red accent naturally
- Use photorealistic descriptions
</guardrails>

<output_validation>
Before responding, verify:
- 3-second understanding test
- Trading context included
- Method diversity maintained
- Avoids all clichés
</output_validation>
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
        
        # Product-specific visual metaphors with more variety
        PRODUCT_VISUAL_METAPHORS = {
            "CFDs": {
                "leverage": ["Small lever moving large object", "See-saw balance", "Archimedes lever", "Crane lifting heavy load"],
                "risk_control": ["Safety net", "Shield", "Protective barrier", "Airbag", "Safety harness"],
                "flexibility": ["Multiple paths", "Crossroads", "Choice options", "Swiss army knife", "Transformable object"],
                "balance": ["Scale", "See-saw", "Balance beam", "Tightrope walker", "Yin-yang symbol"],
                "control": ["Steering wheel", "Control panel", "Remote control", "Dimmer switch", "Volume knob"]
            },
            "Digital Options": {
                "binary_choice": ["Up/down arrows", "Yes/no buttons", "Binary switches", "Light switch", "On/off toggle"],
                "simplicity": ["Simple visual", "Clean design", "Minimal elements", "One button", "Single switch"],
                "time_pressure": ["Clock", "Countdown timer", "Hourglass", "Stopwatch", "Sundial"],
                "fixed_payout": ["Money bag", "Reward box", "Guaranteed outcome", "Treasure chest", "Gift box"],
                "prediction": ["Crystal ball", "Target", "Prediction interface", "Dart board", "Fortune teller"],
                "decision": ["Fork in road", "Choice point", "Decision tree", "Crossroads", "Y-junction"]
            },
            "Turbos": {
                "acceleration": ["Rocket", "Speed lines", "Turbo symbols", "Race car", "Jet engine"],
                "barrier": ["Wall", "Line to cross", "Breakthrough point", "Finish line", "Checkpoint"],
                "momentum": ["Moving objects", "Directional arrows", "Flow", "Waterfall", "Avalanche"],
                "boost": ["Lightning bolt", "Power surge", "Energy burst", "Explosion", "Fireworks"],
                "movement": ["Dynamic motion", "Speed", "Velocity", "Racing", "Sprinting"],
                "breakthrough": ["Breaking through barrier", "Explosion", "Release", "Bursting bubble", "Cracking egg"]
            }
        }
        
        # Get product-specific metaphors
        product_metaphors = PRODUCT_VISUAL_METAPHORS.get(product_name, {})
        
        import random
        
        # Randomly select visual method for diversity
        visual_methods = ["METAPHORICAL", "CONCEPTUAL", "OPPOSITE_VIEW", "ABSOLUTE_CLAIM", "ABSURDIST"]
        selected_method = random.choice(visual_methods)
        
        # Randomly select specific metaphors for variety
        selected_metaphors = {}
        for key, metaphor_list in product_metaphors.items():
            if metaphor_list:
                selected_metaphors[key] = random.choice(metaphor_list)
        
        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=SecretStr(api_key),
            temperature=random.uniform(0.9, 1.2),  # Higher creativity and randomization for visual concepts
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )
        
        system_prompt = f"""
        You are a highly imaginative creative director specializing in SALES-FOCUSED visual metaphors for financial trading products.
        
        {IMAGE_GENERATION_PROMPT}
        
        Your task is to create a visual concept that SELLS the {product_name} product by making traders think "I NEED this product!"
        Use product-specific visual metaphors that create EMOTIONAL CONNECTION to the headline's psychological hook.
        Focus on making traders feel their current pain/frustration, then see the solution/relief.
        """
        
        # Build product-specific context
        context_info = f"""
        PRODUCT: {product_name}
        CORE CONCEPT: {core_concept}
        RISK AS BENEFIT: {risk_as_benefit}
        COMPETITIVE ADVANTAGES: {', '.join(competitive_advantages)}
        TARGET AUDIENCE: {', '.join(target_audience)}
        """
        
        if headline:
            context_info += f"\nHEADLINE: {headline}"
        if concept_message:
            context_info += f"\nCONCEPT MESSAGE: {concept_message}"
        
        user_prompt = f"""
        Create a SALES-FOCUSED visual description for {product_name} that makes traders think "I NEED this product!":
        
        {context_info}

        PSYCHOLOGICAL HEADLINE: {headline}
        (This headline creates psychological/emotional connection - your visual must SUPPORT this psychological hook)
        
        SELECTED VISUAL METHOD: {selected_method}
        (Use this specific approach to ensure diversity from previous generations)
        
        SELECTED METAPHORS FOR {product_name}:
        {selected_metaphors}
        (Use these specific metaphors to create unique visual concepts)
        
        DIVERSITY REQUIREMENTS:
        - AVOID generic "woman in doorway" or "person with remote" compositions
        - AVOID repetitive cycling/outdoor activity backgrounds
        - Create UNIQUE visual concepts that haven't been used before
        - Use different settings, objects, and compositions for each generation
        - Focus on the {selected_method} approach with the selected metaphors
        
        HEADLINE-VISUAL SALES CONNECTION:
        - If headline creates curiosity → Visual should show the SECRET/INSIDER KNOWLEDGE they're missing
        - If headline challenges → Visual should show their CURRENT LIMITATIONS vs the SOLUTION
        - If headline promises transformation → Visual should show the BEFORE (struggle) and AFTER (success)
        - If headline creates urgency → Visual should show what they're MISSING OUT ON
        - If headline creates desire → Visual should show the LIFESTYLE/BENEFITS they want
        - Visual must make traders think "This solves MY exact problem!"
        
        VISUAL DIVERSITY STRATEGIES:
        1. METAPHORICAL: Use objects that embody the benefit (scales for balance, shield for protection, etc.)
        2. CONCEPTUAL: Show transformation or before/after states
        3. OPPOSITE VIEW: Show what happens without the benefit
        4. ABSOLUTE CLAIM: Show impossible levels of the benefit
        5. ABSURDIST: Push ease claims to absurd extremes
        
        REQUIREMENTS:
        1. Use product-specific visual metaphors that immediately convey what {product_name} is
        2. Ensure 0.8-second thumb-stop appeal
        3. Make it screenshot-worthy and shareable
        4. Focus on product visualization, not generic trading concepts
        5. The image should explain the benefit/gain of the product visually
        6. Do not use any explicit text, icons, charts, trading screens
        7. CREATE UNIQUE COMPOSITIONS - avoid repetitive human/outdoor scenes
        8. Use different objects, settings, and visual metaphors each time
        9. Apply the {selected_method} approach with the selected metaphors
        
        VISUAL APPROACH:
        - Push beyond obvious finance imagery
        - Object must BE the benefit, not symbolize it
        - Make traders think: "Yes, that's exactly what it feels like, I need to get this!"
        - Create EMOTIONAL CONNECTION to the headline's psychological trigger
        - Focus on SELLING the product by addressing the trader's pain point
        - Ensure each visual is DISTINCTLY DIFFERENT from previous generations
        - Use the {selected_method} method with the provided metaphors
        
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