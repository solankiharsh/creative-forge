"""
Big Ideas Generator Tool - Enhanced with Master.py Methodology
Generates Apple/Nike style big ideas using sophisticated psychological triggers,
stylistic voices, and Tree of Thoughts methodology from master.py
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

# PSYCHOLOGICAL TECHNIQUES FROM MASTER.PY (33 TECHNIQUES)
PSYCHOLOGICAL_TECHNIQUES = {
    "loss_aversion": {
        "name": "Loss Aversion",
        "description": "People are more motivated to avoid losses than to achieve equivalent gains",
        "example": "Don't risk losing everything - protect your investments today",
        "trigger_words": ["lose", "risk", "miss", "avoid", "protect"]
    },
    "social_proof": {
        "name": "Social Proof", 
        "description": "Show that others are using or endorsing to make it seem popular and trustworthy",
        "example": "Join 2.5M traders who chose our platform",
        "trigger_words": ["join", "millions", "users", "community", "popular"]
    },
    "scarcity": {
        "name": "Scarcity",
        "description": "Highlight limited availability or time to create urgency and drive action",
        "example": "Limited spots available - secure yours now",
        "trigger_words": ["limited", "exclusive", "only", "few", "rare"]
    },
    "authority": {
        "name": "Authority",
        "description": "People defer to experts and figures of authority",
        "example": "Trusted by financial professionals worldwide",
        "trigger_words": ["expert", "professional", "trusted", "proven", "certified"]
    },
    "reciprocity": {
        "name": "Reciprocity",
        "description": "People feel obligated to return favors or kindness",
        "example": "Free trading signals - our gift to you",
        "trigger_words": ["free", "gift", "bonus", "complimentary", "reward"]
    },
    "curiosity": {
        "name": "Curiosity",
        "description": "Create intrigue and desire to learn more",
        "example": "The trading secret Wall Street doesn't want you to know",
        "trigger_words": ["secret", "hidden", "discover", "reveal", "mystery"]
    },
    "FOMO": {
        "name": "Fear of Missing Out",
        "description": "The anxiety that others might be having rewarding experiences",
        "example": "Don't miss the market rally everyone's talking about",
        "trigger_words": ["don't miss", "everyone's", "trending", "happening", "now"]
    },
    "urgency": {
        "name": "Urgency",
        "description": "Create time pressure for immediate action",
        "example": "Market opportunity closing fast - act now",
        "trigger_words": ["now", "fast", "quickly", "immediate", "urgent"]
    }
}

# STYLISTIC VOICES FROM MASTER.PY
STYLISTIC_VOICES = {
    "ogilvy": {
        "name": "Ogilvy",
        "description": "Authoritative, clear, and benefit-driven. Educates and persuades through information",
        "characteristics": ["factual", "credible", "research-backed", "sophisticated", "trustworthy"],
        "tone": "Professional expert speaking to informed audience",
        "examples": ["The secret Goldman uses", "What top 1% know daily", "How pros beat markets"]
    },
    "bernbach": {
        "name": "Bernbach", 
        "description": "Clever, witty, and emotional. Connects through intelligence and shared feeling",
        "characteristics": ["creative", "surprising", "human", "emotional", "conversational", "memorable"],
        "tone": "Smart friend sharing insider knowledge with warmth and humor",
        "examples": ["Why banks fear you", "Imagine beating Goldman", "What if you won?"]
    },
    "reeves": {
        "name": "Reeves",
        "description": "Direct and single-minded. Drills one Unique Selling Proposition with maximum clarity",
        "characteristics": ["blunt", "urgent", "focused", "no-nonsense", "action-oriented", "memorable"],
        "tone": "Urgent commander giving clear orders for immediate action",
        "examples": ["Beat Wall Street", "Crush slow execution", "Trade faster. Win more."]
    }
}

# BRAND TONES FROM MASTER.PY
BRAND_TONES = {
    "expert_authoritative": {
        "name": "Expert & Authoritative",
        "description": "Data-driven expertise with sophisticated psychological triggers",
        "temperature": 0.3,
        "primary_voice": "ogilvy",
        "voice_distribution": {"ogilvy": 70, "reeves": 20, "bernbach": 10}
    },
    "professional": {
        "name": "Professional",
        "description": "Clean, reliable business communication",
        "temperature": 0.4,
        "primary_voice": "ogilvy",
        "voice_distribution": {"ogilvy": 60, "bernbach": 30, "reeves": 10}
    },
    "casual_friendly": {
        "name": "Casual & Friendly",
        "description": "Approachable, warm communication that builds connection",
        "temperature": 0.7,
        "primary_voice": "bernbach",
        "voice_distribution": {"bernbach": 70, "ogilvy": 20, "reeves": 10}
    },
    "urgent_action": {
        "name": "Urgent & Action-Oriented",
        "description": "Direct, compelling communication focused on immediate action",
        "temperature": 0.6,
        "primary_voice": "reeves",
        "voice_distribution": {"reeves": 85, "ogilvy": 10, "bernbach": 5}
    }
}

# PRIMARY OBJECTIVES FROM MASTER.PY
PRIMARY_OBJECTIVES = {
    "brand_awareness": {
        "name": "Brand Awareness",
        "focus": "visibility and recognition",
        "triggers": ["social_proof", "authority", "unity"],
        "power_words": ["global", "regulated", "recognized", "trusted"]
    },
    "lead_generation": {
        "name": "Lead Generation", 
        "focus": "capture potential customers",
        "triggers": ["curiosity", "FOMO", "reciprocity"],
        "power_words": ["discover", "reveal", "secret", "exclusive"]
    },
    "drive_sales": {
        "name": "Drive Sales",
        "focus": "convert prospects to customers", 
        "triggers": ["loss_aversion", "urgency", "scarcity"],
        "power_words": ["profit", "earn", "win", "gain"]
    },
    "engagement": {
        "name": "Engagement",
        "focus": "build community and interactions",
        "triggers": ["social_proof", "curiosity", "unity"],
        "power_words": ["join", "share", "connect", "community"]
    }
}

class BigIdeasInputSchema(BaseModel):
    campaign_description: str = Field(description="Campaign description or brief")
    target_audience: str = Field(description="Target audience description", default="traders")
    brand_tone: str = Field(description="Brand tone: expert_authoritative, professional, casual_friendly, or urgent_action", default="professional")
    primary_objective: str = Field(description="Primary objective: brand_awareness, lead_generation, drive_sales, or engagement", default="drive_sales")
    num_ideas: int = Field(description="Number of big ideas to generate", default=5)
    synthesis_approach: str = Field(description="Synthesis approach: 2-layer or 3-layer", default="3-layer")

def extract_concept_card(campaign_description: str) -> Dict[str, Any]:
    """Extract strategic parameters from campaign description - similar to master.py"""
    
    try:
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')
        
        if not api_key:
            raise ValueError("OpenAI API key is not configured")
            
        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=SecretStr(api_key),
            temperature=0.1,  # Low temp for factual extraction
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )
        
        concept_card_prompt = """
        <objective>
        Extract WhatsApp/Telegram-friendly campaign essence from the provided text into structured parameters.
        Focus on benefits over features, simplicity over complexity, and mobile-friendly messaging.
        </objective>

        <instructions>
        Analyze the campaign brief and extract ALL 6 strategic parameters below.
        EVERY field is REQUIRED - do not skip any:

        1. Core Idea - Simple one-liner of what the product does (mobile-friendly)
        2. Insight/Spark - Why this matters + main benefit/advantage (not technical features)
        3. Execution Hints - How it works in simple terms (avoid technical jargon)
        4. Audience Relevance - Who needs this + emotional payoff (confidence, control, peace of mind)
        5. Key Benefits - EXACTLY 3 concrete benefits that work in social messaging
        6. Competitive Edge - What makes this different/better (focus on user benefits)

        Focus on WHATSAPP/TELEGRAM-FRIENDLY messaging:
        - Simple, benefit-focused language
        - Risk as advantage (limited risk, predefined risk)
        - Flexibility and choice emphasis
        - Emotional payoffs over technical features
        - Mobile-optimized phrases
        </instructions>

        <output_format>
        Return EXACTLY this JSON structure with ALL 6 fields populated:
        {
            "core_idea": "one-line campaign description",
            "insight": "why this matters now / market gap",
            "execution": "channels, format, mechanics", 
            "relevance": "Target: [specific audience] | Payoff: [emotional outcome]",
            "key_benefits": [
                "benefit 1 - specific and concrete",
                "benefit 2 - specific and concrete", 
                "benefit 3 - specific and concrete"
            ],
            "competitive_edge": "unique differentiation"
        }
        </output_format>
        """
        
        messages = [
            {"role": "system", "content": "You are a strategic campaign analyst. Extract facts objectively. Return ONLY the required JSON."},
            {"role": "user", "content": concept_card_prompt},
            {"role": "user", "content": f"<campaign_brief>\n{campaign_description}\n</campaign_brief>"}
        ]
        
        response = llm.invoke(messages)
        
        # Log the raw response for debugging
        raw_content = response.content if hasattr(response, 'content') else str(response)
        logger.info(f"OpenAI raw response for concept card: {raw_content[:500]}...")
        
        # Handle empty or None response
        if not raw_content or raw_content.strip() == "":
            raise ValueError("OpenAI returned empty response")
        
        # Try to clean the response if it has markdown formatting
        content = raw_content.strip()
        if content.startswith('```json'):
            content = content[7:]
        if content.endswith('```'):
            content = content[:-3]
        if content.startswith('```'):
            content = content[3:]
        content = content.strip()
        
        concept_card = json.loads(content)
        
        # Validate required fields
        required_fields = ["core_idea", "insight", "execution", "relevance", "key_benefits", "competitive_edge"]
        missing_fields = [field for field in required_fields if field not in concept_card]
        
        if missing_fields:
            raise ValueError(f"Concept card extraction failed: Missing required fields: {missing_fields}")
            
        if not isinstance(concept_card.get("key_benefits"), list):
            raise ValueError("Concept card extraction failed: 'key_benefits' must be a list")
            
        return concept_card
        
    except json.JSONDecodeError as e:
        logger.error(f"Concept card extraction failed: Invalid JSON response - {str(e)}")
        logger.error(f"Raw content that failed to parse: {content if 'content' in locals() else 'No content available'}")
        raise ValueError(f"Concept card extraction failed: Invalid JSON response - {str(e)}")
    except Exception as e:
        logger.error(f"Concept card extraction failed: {str(e)}")
        raise RuntimeError(f"Concept card extraction failed: {str(e)}")

def big_ideas_generator_impl(
    campaign_description: str,
    target_audience: str = "traders",
    brand_tone: str = "professional", 
    primary_objective: str = "drive_sales",
    num_ideas: int = 5,
    synthesis_approach: str = "3-layer"
) -> Dict[str, Any]:
    """
    Generate big campaign ideas using Tree of Thoughts methodology from master.py:
    1. Extract concept card (strategic foundation)
    2. Generate ideas using psychological triggers and stylistic voices
    3. Apply synthesis methodology (2-layer or 3-layer)
    """
    
    try:
        logger.info(f"Starting enhanced big ideas generation for {target_audience}")
        
        # Validate inputs
        if brand_tone not in BRAND_TONES:
            raise ValueError(f"Invalid brand_tone '{brand_tone}'. Must be one of: {list(BRAND_TONES.keys())}")
            
        if primary_objective not in PRIMARY_OBJECTIVES:
            raise ValueError(f"Invalid primary_objective '{primary_objective}'. Must be one of: {list(PRIMARY_OBJECTIVES.keys())}")
        
        # Step 1: Extract Concept Card (strategic foundation)
        logger.info("Step 1: Extracting strategic concept card...")
        concept_card = extract_concept_card(campaign_description)
        logger.info(f"Concept extracted: {concept_card.get('core_idea', 'Campaign concept')}")
        
        # Get configuration
        objective = PRIMARY_OBJECTIVES[primary_objective]
        tone = BRAND_TONES[brand_tone]
        
        # Step 2: Generate Big Ideas using enhanced methodology
        logger.info("Step 2: Generating big ideas with synthesis methodology...")
        big_ideas = generate_enhanced_big_ideas(
            concept_card, target_audience, objective, tone, num_ideas, synthesis_approach
        )
        
        # Calculate statistics
        trigger_distribution = {}
        voice_distribution = {}
        for idea in big_ideas:
            trigger = idea.get("psychological_trigger", "unknown")
            voice = idea.get("stylistic_voice", "unknown")
            trigger_distribution[trigger] = trigger_distribution.get(trigger, 0) + 1
            voice_distribution[voice] = voice_distribution.get(voice, 0) + 1
            
        return {
            "success": True,
            "big_ideas": big_ideas,
            "summary": {
                "total_ideas": len(big_ideas),
                "target_audience": target_audience,
                "brand_tone": brand_tone,
                "primary_objective": primary_objective,
                "synthesis_approach": synthesis_approach,
                "psychological_triggers_used": list(trigger_distribution.keys()),
                "stylistic_voices_used": list(voice_distribution.keys()),
                "trigger_distribution": trigger_distribution,
                "voice_distribution": voice_distribution
            },
            "metadata": {
                "concept_card": concept_card,
                "architecture": "Enhanced synthesis with Tree of Thoughts methodology",
                "methodology": "2-layer and 3-layer synthesis from master.py"
            },
            "generated_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in enhanced big ideas generator: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "big_ideas": []
        }

def generate_enhanced_big_ideas(
    concept_card: Dict[str, Any],
    target_audience: str,
    objective: Dict[str, Any],
    tone: Dict[str, Any],
    num_ideas: int,
    synthesis_approach: str
) -> List[Dict[str, Any]]:
    """Generate big ideas using enhanced synthesis methodology from master.py"""

    try:
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')
        
        if not api_key:
            raise ValueError("OpenAI API key is not configured")
            
        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=SecretStr(api_key),
            temperature=tone.get('temperature', 0.8),  # Use tone-specific temperature
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )

        # Select psychological triggers and voices based on objective and tone
        preferred_triggers = objective.get('triggers', [])
        voice_distribution = tone.get('voice_distribution', {})
        primary_voice = tone.get('primary_voice', 'ogilvy')

        enhanced_prompt = f"""
        <objective>
        Generate {num_ideas} Apple/Nike caliber big campaign ideas using enhanced synthesis methodology.
        </objective>

        <strategic_foundation>
        Core Idea: {concept_card.get('core_idea', 'Campaign concept')}
        Market Insight: {concept_card.get('insight', 'Market opportunity')}
        Target Audience: {target_audience}
        Key Benefits: {', '.join(concept_card.get('key_benefits', []))}
        Competitive Edge: {concept_card.get('competitive_edge', 'Unique positioning')}
        </strategic_foundation>

        <synthesis_methodology>
        Approach: {synthesis_approach}
        
        {synthesis_approach.upper()} SYNTHESIS REQUIREMENTS:
        {"- Combine psychological trigger + stylistic voice + formula category" if synthesis_approach == "3-layer" else "- Combine psychological trigger + stylistic voice OR formula category + stylistic voice"}
        - Ensure all elements amplify each other harmoniously
        - Match approach to campaign objective: {objective['name']} - {objective['focus']}
        - Apply brand tone: {tone['name']} - {tone['description']}
        </synthesis_methodology>

        <psychological_triggers>
        Preferred triggers for {objective['name']}:
        {chr(10).join([f"- {trigger}: {PSYCHOLOGICAL_TECHNIQUES.get(trigger, {}).get('description', 'N/A')}" for trigger in preferred_triggers])}
        
        Available triggers: {', '.join(PSYCHOLOGICAL_TECHNIQUES.keys())}
        </psychological_triggers>

        <stylistic_voices>
        Primary Voice: {primary_voice} ({STYLISTIC_VOICES.get(primary_voice, {}).get('description', 'N/A')})
        Voice Distribution: {voice_distribution}
        
        Voice Characteristics:
        {chr(10).join([f"- {voice}: {STYLISTIC_VOICES.get(voice, {}).get('tone', 'N/A')}" for voice in voice_distribution.keys()])}
        </stylistic_voices>

        <apple_nike_standards>
        Think like Apple's "Think Different" or Nike's "Just Do It":
        - Bold, memorable concepts that transcend product features
        - Emotional connection over technical specifications
        - Universal human truths applied to trading/finance
        - Aspirational yet achievable
        - Simple but profound messaging
        - Visual storytelling potential
        - Cultural relevance and resonance
        </apple_nike_standards>

        <big_idea_structure>
        For each idea, provide:
        1. Concept Name: The big idea title (2-4 words, campaign-worthy)
        2. Core Message: The deeper meaning and promise (1-2 sentences)
        3. Visual Concept: How this would look in advertising (vivid description)
        4. Emotional Impact: What the audience should feel
        5. Tagline Options: 3 potential taglines that capture the essence
        6. Execution Ideas: 3 ways this could be brought to life across channels
        7. Synthesis Elements: Which trigger, voice, and approach were used
        </big_idea_structure>

        Generate exactly {num_ideas} big ideas using {synthesis_approach} synthesis.
        Distribute across different psychological triggers and stylistic voices for variety.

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
                    "execution_ideas": [
                        "Documentary-style videos following real traders' journeys",
                        "Interactive platform that helps users define their trading goals",
                        "Community campaign where users share their 'trading truth' stories"
                    ],
                    "psychological_trigger": "altercasting",
                    "stylistic_voice": "bernbach",
                    "synthesis_approach": "{synthesis_approach}",
                    "target_audience": "{target_audience}",
                    "compliance_notes": "Focuses on personal empowerment rather than financial promises"
                }}
            ]
        }}
        """

        messages = [
            {
                "role": "system",
                "content": "You are a creative strategist who develops Apple/Nike caliber campaign ideas using sophisticated psychological triggers and stylistic voices. Think big, bold, and emotionally resonant. Return ONLY valid JSON."
            },
            {"role": "user", "content": enhanced_prompt}
        ]

        response = llm.invoke(messages)
        
        # Log the raw response for debugging
        raw_content = response.content if hasattr(response, 'content') else str(response)
        logger.info(f"OpenAI raw response for big ideas: {raw_content[:500]}...")
        
        # Handle empty or None response
        if not raw_content or raw_content.strip() == "":
            raise ValueError("OpenAI returned empty response")
        
        # Try to clean the response if it has markdown formatting
        content = raw_content.strip()
        if content.startswith('```json'):
            content = content[7:]
        if content.endswith('```'):
            content = content[:-3]
        if content.startswith('```'):
            content = content[3:]
        content = content.strip()
        
        result = json.loads(content)
        ideas = result.get("ideas", [])

        # Add metadata to each idea
        for i, idea in enumerate(ideas):
            idea["id"] = f"big_idea_{i+1}_{datetime.now().timestamp()}"
            idea["generated_at"] = datetime.now().isoformat()
            idea["objective_alignment"] = objective['name']
            idea["brand_tone"] = tone['name']

        return ideas

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse enhanced big ideas JSON: {e}")
        logger.error(f"Raw content that failed to parse: {content if 'content' in locals() else 'No content available'}")
        raise ValueError(f"Invalid JSON response from LLM: {str(e)}")
    except Exception as e:
        logger.error(f"Error generating enhanced big ideas: {e}")
        raise RuntimeError(f"Big ideas generation failed: {str(e)}")

# Remove old functions - replaced by enhanced methodology

@tool(
    "big_ideas_generator",
    description="Generate Apple/Nike style big ideas using Tree of Thoughts methodology with psychological triggers and stylistic voices",
    args_schema=BigIdeasInputSchema,
)
def big_ideas_generator(
    campaign_description: str,
    target_audience: str = "traders",
    brand_tone: str = "professional",
    primary_objective: str = "drive_sales", 
    num_ideas: int = 5,
    synthesis_approach: str = "3-layer"
) -> Dict[str, Any]:
    """Tool wrapper for enhanced big ideas generator with Tree of Thoughts methodology"""
    return big_ideas_generator_impl(
        campaign_description=campaign_description,
        target_audience=target_audience,
        brand_tone=brand_tone,
        primary_objective=primary_objective,
        num_ideas=num_ideas,
        synthesis_approach=synthesis_approach
    )

# Expose implementation function for direct calling
big_ideas_generator_func = big_ideas_generator_impl