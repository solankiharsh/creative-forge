"""
Big Ideas Generator Tool
Generates Apple/Nike style big ideas for trading platform campaigns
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

# Big Ideas Frameworks inspired by Apple/Nike campaigns
BIG_IDEAS_FRAMEWORKS = {
    "transformation": {
        "name": "Transformation Framework",
        "description": "Focus on the transformation journey from novice to expert",
        "examples": [
            "Think Different - Apple",
            "Just Do It - Nike",
            "The Future is Now"
        ],
        "emotional_triggers": ["empowerment", "aspiration", "achievement"],
        "messaging_angles": [
            "From hesitation to confidence",
            "From learning to earning",
            "From dreaming to achieving"
        ]
    },
    "rebellion": {
        "name": "Rebellion Framework",
        "description": "Challenge the status quo and traditional ways",
        "examples": [
            "Think Different - Apple",
            "Revolution in Trading",
            "Break the Rules"
        ],
        "emotional_triggers": ["rebellion", "independence", "disruption"],
        "messaging_angles": [
            "Against traditional banking",
            "Against complex trading",
            "Against limited access"
        ]
    },
    "community": {
        "name": "Community Framework",
        "description": "Building a community of like-minded individuals",
        "examples": [
            "Find Your Greatness - Nike",
            "Belong to Something Greater",
            "Join the Movement"
        ],
        "emotional_triggers": ["belonging", "unity", "social_proof"],
        "messaging_angles": [
            "Traders united",
            "Global community",
            "Shared success"
        ]
    },
    "innovation": {
        "name": "Innovation Framework",
        "description": "Leading with cutting-edge technology and solutions",
        "examples": [
            "The Future is Here - Apple",
            "Innovation That Moves You",
            "Next-Level Trading"
        ],
        "emotional_triggers": ["curiosity", "progress", "excellence"],
        "messaging_angles": [
            "Advanced technology",
            "Smart solutions",
            "Future-ready platform"
        ]
    },
    "empowerment": {
        "name": "Empowerment Framework",
        "description": "Giving power and control to individuals",
        "examples": [
            "Your Potential, Our Platform",
            "Power to the Traders",
            "Control Your Future"
        ],
        "emotional_triggers": ["control", "confidence", "independence"],
        "messaging_angles": [
            "Take control",
            "Your decisions matter",
            "Unlimited potential"
        ]
    }
}

class BigIdeasInputSchema(BaseModel):
    campaign_description: str = Field(description="Campaign description or brief")
    target_audience: str = Field(description="Target audience description", default="traders")
    brand_tone: str = Field(description="Brand tone: professional, casual_friendly, or urgent_action", default="professional")
    framework: Optional[str] = Field(description="Specific framework to use (transformation, rebellion, community, innovation, empowerment)", default=None)
    num_ideas: int = Field(description="Number of big ideas to generate", default=5)

def big_ideas_generator_impl(
    campaign_description: str,
    target_audience: str = "traders",
    brand_tone: str = "professional",
    framework: Optional[str] = None,
    num_ideas: int = 5
) -> Dict[str, Any]:
    """
    Generate big campaign ideas using Apple/Nike style frameworks:
    - Transformation journeys
    - Rebellion against status quo
    - Community building
    - Innovation leadership
    - Individual empowerment
    """

    try:
        logger.info(f"Generating {num_ideas} big ideas for {target_audience}")

        # Initialize LLM with higher creativity using config service
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')

        if not api_key:
            raise ValueError("OpenAI API key is not configured. Please configure it in Settings.")

        llm = ChatOpenAI(
            model="gpt-4o",  # Use available model from config
            api_key=SecretStr(api_key),
            temperature=0.8,  # High creativity for big ideas
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )

        # Select frameworks to use
        if framework and framework in BIG_IDEAS_FRAMEWORKS:
            frameworks_to_use = [framework]
        else:
            # Use all frameworks for diversity
            frameworks_to_use = list(BIG_IDEAS_FRAMEWORKS.keys())

        # Generate big ideas
        big_ideas = []
        ideas_per_framework = max(1, num_ideas // len(frameworks_to_use))

        for fw_name in frameworks_to_use:
            if len(big_ideas) >= num_ideas:
                break

            framework_data = BIG_IDEAS_FRAMEWORKS[fw_name]

            try:
                framework_ideas = generate_ideas_for_framework(
                    llm, campaign_description, target_audience, brand_tone,
                    fw_name, framework_data, ideas_per_framework
                )

                big_ideas.extend(framework_ideas)

            except Exception as e:
                logger.error(f"Error generating ideas for framework {fw_name}: {e}")
                continue

        # Ensure we have the requested number of ideas
        big_ideas = big_ideas[:num_ideas]

        # If we don't have enough, generate more with mixed frameworks
        while len(big_ideas) < num_ideas:
            try:
                additional_idea = generate_fallback_idea(
                    campaign_description, target_audience, len(big_ideas) + 1
                )
                big_ideas.append(additional_idea)
            except:
                break

        # Calculate framework distribution
        framework_distribution = {}
        for idea in big_ideas:
            fw = idea.get("framework", "unknown")
            framework_distribution[fw] = framework_distribution.get(fw, 0) + 1

        return {
            "success": True,
            "big_ideas": big_ideas,
            "summary": {
                "total_ideas": len(big_ideas),
                "frameworks_used": list(framework_distribution.keys()),
                "framework_distribution": framework_distribution,
                "target_audience": target_audience,
                "brand_tone": brand_tone
            },
            "generated_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"Error in big ideas generator: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "big_ideas": []
        }

def generate_ideas_for_framework(
    llm: ChatOpenAI,
    campaign_description: str,
    target_audience: str,
    brand_tone: str,
    framework_name: str,
    framework_data: Dict[str, Any],
    num_ideas: int
) -> List[Dict[str, Any]]:
    """Generate big ideas for a specific framework"""

    prompt = f"""
    Generate {num_ideas} big campaign ideas using the {framework_data["name"]} approach.

    <framework_context>
    Framework: {framework_data["name"]}
    Description: {framework_data["description"]}

    Inspiration Examples:
    {chr(10).join([f"- {ex}" for ex in framework_data["examples"]])}

    Emotional Triggers: {", ".join(framework_data["emotional_triggers"])}

    Messaging Angles:
    {chr(10).join([f"- {angle}" for angle in framework_data["messaging_angles"]])}
    </framework_context>

    <campaign_context>
    Campaign Description: {campaign_description[:300]}...
    Target Audience: {target_audience}
    Brand Tone: {brand_tone}
    </campaign_context>

    <apple_nike_style_requirements>
    Think like Apple's "Think Different" or Nike's "Just Do It":
    - Bold, memorable concepts that transcend product features
    - Emotional connection over technical specifications
    - Universal human truths applied to trading
    - Aspirational yet achievable
    - Simple but profound messaging
    - Visual storytelling potential
    </apple_nike_style_requirements>

    <big_idea_structure>
    For each idea, provide:
    1. Concept Name: The big idea title (2-4 words, campaign-worthy)
    2. Core Message: The deeper meaning and promise (1-2 sentences)
    3. Visual Concept: How this would look in advertising (vivid description)
    4. Emotional Impact: What the audience should feel
    5. Tagline Options: 3 potential taglines that capture the essence
    </big_idea_structure>

    Generate exactly {num_ideas} big ideas following this framework.

    Return ONLY valid JSON:
    {{
        "ideas": [
            {{
                "concept": "Trade Your Truth",
                "message": "Trading isn't just about money—it's about having the courage to back your convictions and create the life you believe you deserve.",
                "visual_concept": "Diverse individuals in real-world settings making confident decisions: a teacher after school, a parent at home, a student in a café. Each has their trading platform open, but the focus is on their determined expressions and authentic environments.",
                "emotional_impact": "Empowerment and authentic self-expression",
                "taglines": [
                    "Trade Your Truth",
                    "Your Vision, Your Platform",
                    "Believe. Trade. Achieve."
                ],
                "framework": "{framework_name}",
                "target_audience": "{target_audience}",
                "compliance_notes": "Focuses on personal empowerment rather than financial promises"
            }}
        ]
    }}
    """

    try:
        response = llm.invoke([
            {
                "role": "system",
                "content": "You are a creative strategist who develops Apple/Nike caliber campaign ideas. Think big, bold, and emotionally resonant. Return ONLY valid JSON."
            },
            {"role": "user", "content": prompt}
        ])

        result = json.loads(response.content)
        ideas = result.get("ideas", [])

        # Add metadata to each idea
        for idea in ideas:
            idea["framework"] = framework_name
            idea["generated_at"] = datetime.now().isoformat()
            idea["id"] = f"{framework_name}_{len(ideas)}_{datetime.now().timestamp()}"

        return ideas

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse big ideas JSON for {framework_name}: {e}")
        return []
    except Exception as e:
        logger.error(f"Error generating ideas for {framework_name}: {e}")
        return []

def generate_fallback_idea(campaign_description: str, target_audience: str, index: int) -> Dict[str, Any]:
    """Generate a simple fallback big idea"""

    fallback_ideas = [
        {
            "concept": "Your Trading Journey",
            "message": "Every expert was once a beginner. Start your trading journey with confidence and professional guidance.",
            "visual_concept": "Split screen showing the same person: left side as a curious beginner, right side as a confident trader, connected by a flowing path representing growth and learning.",
            "emotional_impact": "Hope and achievable progress",
            "taglines": ["Start Your Journey", "From Learning to Earning", "Your Success Story Starts Here"],
            "framework": "transformation",
            "compliance_notes": "Educational focus, no profit guarantees"
        },
        {
            "concept": "Trade Differently",
            "message": "Why settle for traditional when you can trade with innovation, transparency, and tools designed for modern traders?",
            "visual_concept": "Modern, clean trading environment contrasted with old-fashioned, cluttered financial settings. Focus on clarity, simplicity, and user-friendly technology.",
            "emotional_impact": "Innovation and progress",
            "taglines": ["Trade Differently", "Modern Trading Made Simple", "The Future of Trading"],
            "framework": "innovation",
            "compliance_notes": "Platform features focus, educational approach"
        },
        {
            "concept": "Join the Trading Community",
            "message": "You're not alone in your trading journey. Join millions of traders who support, learn from, and grow with each other.",
            "visual_concept": "Global network visualization showing connected traders from different countries and backgrounds, sharing knowledge and celebrating successes together.",
            "emotional_impact": "Belonging and community support",
            "taglines": ["You're Not Alone", "Trade Together", "Global Trading Family"],
            "framework": "community",
            "compliance_notes": "Community focus, social learning emphasis"
        }
    ]

    idea = fallback_ideas[index % len(fallback_ideas)].copy()
    idea["id"] = f"fallback_{index}_{datetime.now().timestamp()}"
    idea["generated_at"] = datetime.now().isoformat()
    idea["target_audience"] = target_audience

    return idea

class CampaignThemeInputSchema(BaseModel):
    core_message: str = Field(description="Core campaign message or theme")
    target_audience: str = Field(description="Target audience description", default="traders")
    campaign_goals: List[str] = Field(description="List of campaign goals", default=["awareness", "acquisition"])
    brand_values: List[str] = Field(description="List of brand values", default=["innovation", "transparency", "education"])

def campaign_theme_generator_impl(
    core_message: str,
    target_audience: str = "traders",
    campaign_goals: List[str] = ["awareness", "acquisition"],
    brand_values: List[str] = ["innovation", "transparency", "education"]
) -> Dict[str, Any]:
    """
    Generate overarching campaign themes that can be developed into multiple executions
    """

    try:
        logger.info(f"Generating campaign themes for: {core_message[:50]}...")

        # Initialize LLM using config service
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')

        if not api_key:
            raise ValueError("OpenAI API key is not configured. Please configure it in Settings.")

        llm = ChatOpenAI(
            model="gpt-4o",  # Use available model from config
            api_key=SecretStr(api_key),
            temperature=0.75,
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )

        prompt = f"""
        Generate 3 overarching campaign themes that can spawn multiple executions and touchpoints.

        <brief>
        Core Message: {core_message}
        Target Audience: {target_audience}
        Campaign Goals: {", ".join(campaign_goals)}
        Brand Values: {", ".join(brand_values)}
        </brief>

        <theme_requirements>
        Think of themes like:
        - Nike's "Just Do It" (empowerment/action)
        - Apple's "Think Different" (innovation/creativity)
        - Coca-Cola's "Open Happiness" (emotion/sharing)

        Each theme should:
        - Be broad enough to work across multiple channels
        - Be specific enough to feel authentic to trading
        - Connect emotionally with {target_audience}
        - Support the campaign goals: {", ".join(campaign_goals)}
        - Reflect brand values: {", ".join(brand_values)}
        </theme_requirements>

        <theme_structure>
        For each theme, provide:
        1. Theme Name: The overarching concept (2-4 words)
        2. Core Philosophy: What this theme believes about trading/finance (2-3 sentences)
        3. Emotional Territory: The feeling space this theme owns
        4. Execution Possibilities: 4-5 ways this could be brought to life
        5. Proof Points: How the platform/service delivers on this theme
        6. Tagline Options: 3 potential taglines
        </theme_structure>

        Return ONLY valid JSON:
        {{
            "themes": [
                {{
                    "name": "Your Financial Freedom",
                    "philosophy": "Trading isn't about getting rich quick—it's about taking control of your financial future. Every trade is a step towards the independence you deserve.",
                    "emotional_territory": "Empowerment and self-determination",
                    "execution_possibilities": [
                        "Personal stories of traders who achieved their goals",
                        "Educational content that builds confidence",
                        "Tools that put control in users' hands",
                        "Community features that support independence",
                        "Transparent pricing that respects user autonomy"
                    ],
                    "proof_points": [
                        "No hidden fees or confusing terms",
                        "Educational resources for all skill levels",
                        "Advanced tools for experienced traders",
                        "24/7 customer support when you need it"
                    ],
                    "taglines": [
                        "Your Financial Freedom",
                        "Trade Your Way to Freedom",
                        "Freedom to Trade, Freedom to Choose"
                    ]
                }}
            ]
        }}
        """

        response = llm.invoke([
            {
                "role": "system",
                "content": "You are a strategic creative director developing overarching campaign themes. Think like the best advertising agencies. Return ONLY valid JSON."
            },
            {"role": "user", "content": prompt}
        ])

        result = json.loads(response.content)
        themes = result.get("themes", [])

        # Add metadata
        for theme in themes:
            theme["target_audience"] = target_audience
            theme["campaign_goals"] = campaign_goals
            theme["brand_values"] = brand_values
            theme["generated_at"] = datetime.now().isoformat()

        return {
            "success": True,
            "campaign_themes": themes,
            "summary": {
                "total_themes": len(themes),
                "target_audience": target_audience,
                "campaign_goals": campaign_goals,
                "brand_values": brand_values
            },
            "generated_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"Error in campaign theme generator: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "campaign_themes": []
        }

@tool(
    "big_ideas_generator",
    description="Generate Apple/Nike style big ideas for trading platform campaigns",
    args_schema=BigIdeasInputSchema,
)
def big_ideas_generator(
    campaign_description: str,
    target_audience: str = "traders",
    brand_tone: str = "professional",
    framework: Optional[str] = None,
    num_ideas: int = 5
) -> Dict[str, Any]:
    """Tool wrapper for big ideas generator"""
    return big_ideas_generator_impl(
        campaign_description=campaign_description,
        target_audience=target_audience,
        brand_tone=brand_tone,
        framework=framework,
        num_ideas=num_ideas
    )

@tool(
    "campaign_theme_generator",
    description="Generate overarching campaign themes that can spawn multiple big ideas",
    args_schema=CampaignThemeInputSchema,
)
def campaign_theme_generator(
    core_message: str,
    target_audience: str = "traders",
    campaign_goals: List[str] = ["awareness", "acquisition"],
    brand_values: List[str] = ["innovation", "transparency", "education"]
) -> Dict[str, Any]:
    """Tool wrapper for campaign theme generator"""
    return campaign_theme_generator_impl(
        core_message=core_message,
        target_audience=target_audience,
        campaign_goals=campaign_goals,
        brand_values=brand_values
    )

# Expose implementation functions for direct calling
big_ideas_generator_func = big_ideas_generator_impl
campaign_theme_generator_func = campaign_theme_generator_impl