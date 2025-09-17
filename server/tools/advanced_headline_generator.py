"""
Advanced Headline Generator Tool
Implements the sophisticated Tree of Thoughts methodology from master.py
"""

from pydantic import BaseModel, Field, SecretStr
from typing import Optional, List, Dict, Any
from langchain_core.tools import tool
import json
from datetime import datetime
from langchain_openai import ChatOpenAI
import logging
import re
from services.config_service import config_service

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

# Hook Archetypes from master.py
HOOK_ARCHETYPES = {
    "question": {
        "name": "Question Hook",
        "pattern": "Questions (4 distinct types required)",
        "examples": [
            "Want bigger rewards?",
            "Higher tiers, right?",
            "Unlock more—how?",
            "More tiers or money?"
        ],
        "psychological_trigger": "curiosity",
        "power_words": ["want", "ready", "right", "how", "or"],
        "required_question_types": [
            "Yes/No: Want...? Ready...? (direct, immediate)",
            "Tag: ...right? ...yeah? (confirmation seeking)",
            "Echo: ...—how? ...—why? (compressed curiosity)",
            "Choice: X or Y? (forced choice dilemma)"
        ]
    },
    "negative": {
        "name": "Negative Hook",
        "pattern": "Never/Stop/No more...",
        "examples": [
            "Never lose again",
            "Stop missing out",
            "No more delays",
            "Avoid slow spreads"
        ],
        "psychological_trigger": "loss_aversion",
        "power_words": ["never", "stop", "no more", "avoid", "prevent", "eliminate"]
    },
    "hype_trend": {
        "name": "Hype/Trend Hook",
        "pattern": "Market's/Everyone's/Now...",
        "examples": [
            "Market's heating up",
            "Everyone's joining",
            "Now trending",
            "Hottest deals"
        ],
        "psychological_trigger": "FOMO",
        "power_words": ["trending", "everyone", "hottest", "latest", "breakthrough", "viral"]
    },
    "price_value": {
        "name": "Price/Value Hook",
        "pattern": "$X/Win/Free...",
        "examples": [
            "Win £2K today",
            "Free signals",
            "£100 bonus",
            "Earn rewards"
        ],
        "psychological_trigger": "scarcity",
        "power_words": ["win", "free", "bonus", "prize", "reward", "earn"]
    },
    "command": {
        "name": "Command Hook",
        "pattern": "Join/Start/Trade...",
        "examples": [
            "Join 2.5M users",
            "Start now",
            "Trade smarter",
            "Unlock tiers"
        ],
        "psychological_trigger": "altercasting",
        "power_words": ["join", "start", "trade", "become", "unlock", "access"]
    }
}

PRIMARY_OBJECTIVES = {
    "brand_awareness": {
        "name": "Brand Awareness",
        "focus": "visibility and recognition",
        "headline_approach": "brand-focused messaging, name recognition",
        "triggers": ["social_proof", "bandwagon_effect", "unity", "contrast"],
        "power_words": ["global", "regulated", "2.5M users", "recognized"]
    },
    "lead_generation": {
        "name": "Lead Generation",
        "focus": "capture potential customers",
        "headline_approach": "curiosity-driven, benefit-focused, problem-solution",
        "triggers": ["curiosity", "FOMO", "foot-in-the-door", "reciprocity"],
        "power_words": ["discover", "reveal", "secret", "exclusive"]
    },
    "drive_sales": {
        "name": "Drive Sales",
        "focus": "convert prospects to customers",
        "headline_approach": "sales-driven, offer-focused, immediate benefit",
        "triggers": ["loss_aversion", "urgency", "scarcity", "contrast"],
        "power_words": ["profit", "payout", "commission", "earn"]
    }
}

BRAND_TONES = {
    "professional": {
        "name": "Professional",
        "description": "Clean, reliable business communication",
        "temperature": 0.4,
        "voice_distribution": {"Ogilvy": 60, "Bernbach": 30, "Reeves": 10},
        "char_preference": "25-35"
    },
    "casual_friendly": {
        "name": "Casual & Friendly",
        "description": "Approachable, warm communication that builds connection",
        "temperature": 0.7,
        "voice_distribution": {"Bernbach": 70, "Ogilvy": 20, "Reeves": 10},
        "char_preference": "20-30"
    },
    "urgent_action": {
        "name": "Urgent & Action-Oriented",
        "description": "Direct, compelling communication focused on immediate action",
        "temperature": 0.6,
        "voice_distribution": {"Reeves": 85, "Ogilvy": 10, "Bernbach": 5},
        "char_preference": "20-30"
    }
}

class ConceptCard(BaseModel):
    core_idea: str
    insight: str
    execution: str
    relevance: str
    key_benefits: List[str]
    competitive_edge: str

class HeadlineGeneratorInputSchema(BaseModel):
    campaign_description: str = Field(description="The campaign description or document content")
    primary_objective: str = Field(description="Primary objective: brand_awareness, lead_generation, or drive_sales", default="drive_sales")
    brand_tone: str = Field(description="Brand tone: professional, casual_friendly, or urgent_action", default="professional")
    use_tree_of_thoughts: bool = Field(description="Use Tree of Thoughts methodology for enhanced creativity", default=True)

def advanced_headline_generator_impl(
    campaign_description: str,
    primary_objective: str = "drive_sales",
    brand_tone: str = "professional",
    use_tree_of_thoughts: bool = True
) -> Dict[str, Any]:
    """
    Generate headlines using sophisticated Tree of Thoughts methodology with:
    - Concept card extraction
    - Hook archetype exploration
    - Branch evaluation and expansion
    - 30-character compliance validation
    """

    try:
        logger.info(f"Starting advanced headline generation with ToT={use_tree_of_thoughts}")

        # Validate inputs
        if primary_objective not in PRIMARY_OBJECTIVES:
            raise ValueError(f"Invalid primary_objective '{primary_objective}'. Must be one of: {list(PRIMARY_OBJECTIVES.keys())}")

        if brand_tone not in BRAND_TONES:
            raise ValueError(f"Invalid brand_tone '{brand_tone}'. Must be one of: {list(BRAND_TONES.keys())}")

        # Initialize LLM with dynamic temperature using config service
        tone_config = BRAND_TONES[brand_tone]

        # Get OpenAI configuration from config service
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')

        if not api_key:
            raise ValueError("OpenAI API key is not configured. Please configure it in Settings.")

        llm = ChatOpenAI(
            model="gpt-4o",  # Use available model from config
            api_key=SecretStr(api_key),
            temperature=tone_config["temperature"],
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )

        # Step 1: Extract strategic concept card
        logger.info("Step 1: Extracting strategic concept card...")
        concept_card = extract_concept_card(llm, campaign_description)

        if use_tree_of_thoughts:
            # Step 2-4: Tree of Thoughts methodology
            logger.info("Step 2-4: Using Tree of Thoughts methodology...")
            try:
                headlines_result = generate_headlines_with_tot(
                    llm, campaign_description, concept_card, primary_objective, brand_tone
                )
            except Exception as tot_error:
                logger.warning(f"Tree of Thoughts failed, falling back to direct generation: {tot_error}")
                headlines_result = generate_headlines_direct(
                    llm, campaign_description, concept_card, primary_objective, brand_tone
                )
        else:
            # Direct generation method
            logger.info("Using direct generation method...")
            headlines_result = generate_headlines_direct(
                llm, campaign_description, concept_card, primary_objective, brand_tone
            )

        # Validate character counts with relaxed warnings
        valid_headlines = []
        for headline in headlines_result.get("headlines", []):
            headline_text = headline.get("text", headline) if isinstance(headline, dict) else str(headline)
            char_count = len(headline_text)

            # Accept headlines up to 40 characters, warn only for excessive length
            if char_count <= 40:
                compliance_status = "valid" if char_count <= 30 else "acceptable"
                valid_headlines.append({
                    "text": headline_text,
                    "char_count": char_count,
                    "compliance": compliance_status
                })
                
                # Only warn for headlines over 35 characters (more lenient)
                if char_count > 35:
                    logger.info(f"Headline is longer than ideal: '{headline_text}' ({char_count} chars)")
            else:
                # Only log as warning for headlines over 40 characters
                logger.warning(f"Headline significantly exceeds recommended length: '{headline_text}' ({char_count} chars)")
                # Still include it but mark as non-compliant
                valid_headlines.append({
                    "text": headline_text,
                    "char_count": char_count,
                    "compliance": "too_long"
                })

        return {
            "success": True,
            "headlines": valid_headlines[:10],  # Ensure max 10
            "concept_card": concept_card.model_dump() if hasattr(concept_card, 'model_dump') else concept_card,
            "methodology": "tree_of_thoughts" if use_tree_of_thoughts else "direct",
            "objective": primary_objective,
            "brand_tone": brand_tone,
            "temperature_used": tone_config["temperature"],
            "tot_metadata": headlines_result.get("tot_metadata", {}),
            "total_valid": len(valid_headlines),
            "character_compliance": {
                "ideal": len([h for h in valid_headlines if h['char_count'] <= 30]),
                "acceptable": len([h for h in valid_headlines if h['char_count'] <= 40]),
                "total": len(valid_headlines),
                "compliance_rate": f"{len([h for h in valid_headlines if h['char_count'] <= 40])}/{len(valid_headlines)}"
            }
        }

    except Exception as e:
        logger.error(f"Error in advanced headline generator: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "headlines": [],
            "methodology": "error"
        }

def extract_concept_card(llm: ChatOpenAI, campaign_text: str) -> ConceptCard:
    """Extract strategic concept card from campaign description"""

    concept_prompt = """
    <objective>
    Extract strategic campaign essence from the provided text into structured parameters.
    Be factual and neutral. Do not apply creative interpretation or marketing spin.
    </objective>

    <instructions>
    Analyze the campaign brief and extract ALL 6 strategic parameters below.
    EVERY field is REQUIRED - do not skip any:

    1. Core Idea - What's being offered/promoted (one clear line)
    2. Insight/Spark - Why this matters now or what market gap it fills and what is the USP of the campaign
    3. Execution Hints - How it works, format, key mechanics
    4. Audience Relevance - Who needs this AND what emotional payoff they get
    5. Key Benefits - EXACTLY 3 concrete benefits (not marketing fluff)
    6. Competitive Edge - What makes this different/better

    Be factual and objective. Extract what IS, not what could be.
    </instructions>

    <output_format>
    Return EXACTLY this JSON structure with ALL 6 fields populated: {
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

    CRITICAL: All 6 fields MUST be present. The key_benefits array MUST have exactly 3 items.
    </output_format>
    """

    try:
        response = llm.invoke([
            {"role": "system", "content": "You are a strategic campaign analyst. Extract facts objectively. Return ONLY the required JSON."},
            {"role": "user", "content": concept_prompt},
            {"role": "user", "content": f"<campaign_brief>\n{campaign_text}\n</campaign_brief>"}
        ])

        logger.info(f"OpenAI response type: {type(response.content)}")
        logger.info(f"OpenAI response length: {len(response.content) if response.content else 0}")
        logger.info(f"OpenAI response content preview: {response.content[:200] if response.content else 'EMPTY'}")

        concept_data = extract_json_from_response(response.content)

        # Validate required fields
        required_fields = ["core_idea", "insight", "execution", "relevance", "key_benefits", "competitive_edge"]
        for field in required_fields:
            if field not in concept_data:
                raise ValueError(f"Missing required field: {field}")

        if not isinstance(concept_data.get("key_benefits"), list) or len(concept_data["key_benefits"]) != 3:
            raise ValueError("key_benefits must be a list with exactly 3 items")

        return ConceptCard(**concept_data)

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse concept card JSON: {e}")
        raise ValueError(f"Concept card extraction failed: Invalid JSON response - {str(e)}")
    except Exception as e:
        logger.error(f"Error extracting concept card: {e}")
        raise RuntimeError(f"Concept card extraction failed: {str(e)}")

def generate_headlines_with_tot(
    llm: ChatOpenAI,
    campaign_text: str,
    concept_card: ConceptCard,
    primary_objective: str,
    brand_tone: str
) -> Dict[str, Any]:
    """Generate headlines using Tree of Thoughts methodology"""

    logger.info("Starting Tree of Thoughts headline generation")

    try:
        # Step 1: Propose branches
        branches = propose_creative_branches(llm, concept_card, primary_objective, brand_tone)

        # Step 2: Evaluate branches
        evaluation = evaluate_branches(llm, branches, primary_objective, brand_tone)

        # Step 3: Expand top branches
        top_branches = evaluation.get("recommended_branches", branches[:3])
        all_headlines = expand_branches(llm, branches, top_branches, concept_card, primary_objective, brand_tone)

        return {
            "headlines": all_headlines[:10],  # Ensure max 10
            "tot_metadata": {
                "branches_proposed": len(branches),
                "branches_expanded": len(top_branches),
                "total_headlines_generated": len(all_headlines)
            },
            "branches_explored": branches,
            "branch_evaluations": evaluation
        }

    except Exception as e:
        logger.error(f"Error in Tree of Thoughts generation: {e}")
        raise RuntimeError(f"Tree of Thoughts headline generation failed: {str(e)}")

def propose_creative_branches(
    llm: ChatOpenAI,
    concept_card: ConceptCard,
    primary_objective: str,
    brand_tone: str
) -> List[Dict[str, Any]]:
    """Propose 5 different hook archetype branches"""

    objective = PRIMARY_OBJECTIVES[primary_objective]
    tone = BRAND_TONES[brand_tone]
    voices = list(tone["voice_distribution"].keys())

    prompt = f"""
    <objective>
    Generate 5 distinct hook archetype approaches for headlines about: {concept_card.core_idea}
    </objective>

    <context>
    Campaign: {concept_card.core_idea}
    Primary Objective: {objective["name"]} - {objective["focus"]}
    Brand Tone: {tone["name"]} - {tone["description"]}
    Key Benefits: {', '.join(concept_card.key_benefits)}
    Competitive Edge: {concept_card.competitive_edge}
    </context>

    <task>
    Propose 5 DIFFERENT hook archetype branches:

    Branch 1: Question Hook - Build intrigue through strategic questions
    Branch 2: Negative Hook - Address fears and pain points directly
    Branch 3: Hype/Trend Hook - Leverage social proof and trending momentum
    Branch 4: Price/Value Hook - Lead with tangible rewards and benefits
    Branch 5: Command Hook - Direct action with identity positioning

    Return ONLY valid JSON:
    {{
        "branches": [
            {{
                "id": "b1",
                "approach": "Question Hook",
                "hook_pattern": "Questions (4 distinct types required)",
                "psychological_trigger": "curiosity",
                "voice": "{voices[0] if voices else 'Ogilvy'}",
                "direction": "Build intrigue through strategic questions",
                "sample_headline": "Want bigger rewards?"
            }},
            {{
                "id": "b2",
                "approach": "Negative Hook",
                "hook_pattern": "Never/Stop/No more...",
                "psychological_trigger": "loss_aversion",
                "voice": "{voices[1] if len(voices) > 1 else 'Bernbach'}",
                "direction": "Address fears and pain points directly",
                "sample_headline": "Never lose again"
            }},
            {{
                "id": "b3",
                "approach": "Hype/Trend Hook",
                "hook_pattern": "Market's/Everyone's/Now...",
                "psychological_trigger": "FOMO",
                "voice": "{voices[0] if voices else 'Reeves'}",
                "direction": "Leverage social proof and trending momentum",
                "sample_headline": "Market's heating up"
            }},
            {{
                "id": "b4",
                "approach": "Price/Value Hook",
                "hook_pattern": "$X/Win/Free...",
                "psychological_trigger": "scarcity",
                "voice": "Any",
                "direction": "Lead with tangible rewards and benefits",
                "sample_headline": "Win £2K today"
            }},
            {{
                "id": "b5",
                "approach": "Command Hook",
                "hook_pattern": "Join/Start/Trade...",
                "psychological_trigger": "altercasting",
                "voice": "Any",
                "direction": "Direct action with identity positioning",
                "sample_headline": "Join 2.5M users"
            }}
        ]
    }}
    </task>
    """

    try:
        response = llm.invoke([
            {"role": "system", "content": "You are a creative strategist exploring different headline approaches. Return ONLY valid JSON."},
            {"role": "user", "content": prompt}
        ])

        logger.info(f"Propose branches response length: {len(response.content) if response.content else 0}")
        logger.info(f"Propose branches response preview: {response.content[:200] if response.content else 'EMPTY'}")

        result = extract_json_from_response(response.content)
        return result.get("branches", [])

    except Exception as e:
        logger.error(f"Error proposing branches: {e}")
        raise RuntimeError(f"Branch proposal failed: {str(e)}")

def evaluate_branches(
    llm: ChatOpenAI,
    branches: List[Dict[str, Any]],
    primary_objective: str,
    brand_tone: str
) -> Dict[str, Any]:
    """Evaluate branches for headline generation potential"""

    objective = PRIMARY_OBJECTIVES[primary_objective]
    tone = BRAND_TONES[brand_tone]

    prompt = f"""
    <objective>
    Evaluate each branch for headline generation potential
    </objective>

    <scoring_criteria>
    - Originality (1-10): How fresh/unexpected is this approach?
    - Brand Fit (1-10): How well does it match {tone["name"]}?
    - Objective Alignment (1-10): How well does it serve {objective["name"]}?
    - Diversity Potential (1-10): How many unique headlines could this generate?
    </scoring_criteria>

    <branches>
    {json.dumps(branches, indent=2)}
    </branches>

    <task>
    Score each branch objectively and provide reasoning.

    Return ONLY valid JSON:
    {{
        "evaluations": [
            {{
                "branch_id": "b1",
                "scores": {{
                    "originality": 8,
                    "brand_fit": 7,
                    "objective_alignment": 9,
                    "diversity_potential": 8,
                    "total": 32
                }},
                "reasoning": "This approach provides strong structural foundation..."
            }}
        ],
        "recommended_branches": [
            "b1",
            "b3",
            "b5"
        ]
    }}
    </task>
    """

    try:
        response = llm.invoke([
            {"role": "system", "content": "You evaluate creative approaches objectively. Return ONLY valid JSON."},
            {"role": "user", "content": prompt}
        ])

        logger.info(f"Evaluate branches response length: {len(response.content) if response.content else 0}")
        logger.info(f"Evaluate branches response preview: {response.content[:200] if response.content else 'EMPTY'}")

        result = extract_json_from_response(response.content)
        return result

    except Exception as e:
        logger.error(f"Error evaluating branches: {e}")
        raise RuntimeError(f"Branch evaluation failed: {str(e)}")

def expand_branches(
    llm: ChatOpenAI,
    branches: List[Dict[str, Any]],
    top_branch_ids: List[str],
    concept_card: ConceptCard,
    primary_objective: str,
    brand_tone: str
) -> List[Dict[str, Any]]:
    """Expand top branches into actual headlines"""

    all_headlines = []

    for branch_id in top_branch_ids:
        branch = next((b for b in branches if b["id"] == branch_id), None)
        if not branch:
            continue

        try:
            branch_headlines = expand_single_branch(llm, branch, concept_card, primary_objective, brand_tone)
            all_headlines.extend(branch_headlines)
        except Exception as e:
            logger.error(f"Error expanding branch {branch_id}: {e}")
            continue

    return all_headlines

def expand_single_branch(
    llm: ChatOpenAI,
    branch: Dict[str, Any],
    concept_card: ConceptCard,
    primary_objective: str,
    brand_tone: str
) -> List[Dict[str, Any]]:
    """Expand a single branch into 4 headlines"""

    objective = PRIMARY_OBJECTIVES[primary_objective]
    tone = BRAND_TONES[brand_tone]

    prompt = f"""
    <objective>
    Generate exactly 4 headlines following this specific hook archetype approach
    </objective>

    <branch_details>
    {json.dumps(branch, indent=2)}
    </branch_details>

    <hook_archetype_focus>
    This branch uses: {branch.get("approach", "Unknown")}
    Pattern: {branch.get("hook_pattern", "N/A")}
    Psychological trigger: {branch.get("psychological_trigger", "N/A")}

    STRICT ADHERENCE REQUIRED:
    - Every headline MUST use this specific hook archetype
    - Every headline MUST follow the hook pattern structure
    - Create variety within the archetype, not outside it
    </hook_archetype_focus>

    <requirements>
    - All headlines MUST follow this branch's hook archetype strictly
    - Target 25-35 characters each (up to 40 acceptable)
    - British spelling, sentence case
    - No periods unless strong statements
    - Each headline must be distinct but unified by the hook archetype
    </requirements>

    <generation_context>
    Core Idea: {concept_card.core_idea}
    Key Benefits: {', '.join(concept_card.key_benefits)}
    Competitive Edge: {concept_card.competitive_edge}
    Objective: {objective["name"]} - {objective["focus"]}
    Brand Tone: {tone["name"]}
    </generation_context>

    <task>
    Generate exactly 4 headlines that exemplify this hook archetype approach.
    Each should be unique but unified by the hook strategy.

    Return ONLY valid JSON:
    {{
        "branch_id": "{branch.get('id', 'unknown')}",
        "headlines": [
            {{
                "text": "Headline text here",
                "char_count": 25,
                "hook_archetype": "{branch.get('approach', 'Unknown')}",
                "approach_used": "How this follows hook archetype",
                "voice_applied": "Voice characteristics shown"
            }}
        ]
    }}
    </task>
    """

    try:
        response = llm.invoke([
            {"role": "system", "content": "You are Headline Hero generating headlines for a specific hook archetype approach. Return ONLY valid JSON."},
            {"role": "user", "content": prompt}
        ])

        logger.info(f"Expand branch response length: {len(response.content) if response.content else 0}")
        logger.info(f"Expand branch response preview: {response.content[:200] if response.content else 'EMPTY'}")

        result = extract_json_from_response(response.content)
        return result.get("headlines", [])

    except Exception as e:
        logger.error(f"Error expanding branch {branch.get('id', 'unknown')}: {e}")
        raise RuntimeError(f"Branch expansion failed for {branch.get('id', 'unknown')}: {str(e)}")

def generate_headlines_direct(
    llm: ChatOpenAI,
    campaign_text: str,
    concept_card: ConceptCard,
    primary_objective: str,
    brand_tone: str
) -> Dict[str, Any]:
    """Generate headlines using direct approach (fallback)"""

    objective = PRIMARY_OBJECTIVES[primary_objective]
    tone = BRAND_TONES[brand_tone]

    prompt = f"""
    Generate 10 compelling headlines for this trading platform campaign:

    Core Idea: {concept_card.core_idea}
    Key Benefits: {', '.join(concept_card.key_benefits)}
    Objective: {objective["name"]} - {objective["focus"]}
    Brand Tone: {tone["name"]} - {tone["description"]}

    Requirements:
    - Target 25-35 characters each (up to 40 acceptable)
    - British spelling, sentence case
    - Use power words: {', '.join(objective["power_words"])}
    - Apply psychological triggers: {', '.join(objective["triggers"])}

    Return exactly 10 headlines as JSON:
    {{
        "headlines": [
            {{"text": "Headline here", "char_count": 20}}
        ]
    }}
    """

    try:
        response = llm.invoke([
            {"role": "system", "content": "Generate compelling trading platform headlines. Return ONLY valid JSON."},
            {"role": "user", "content": prompt}
        ])

        logger.info(f"Direct generation response length: {len(response.content) if response.content else 0}")
        logger.info(f"Direct generation response preview: {response.content[:200] if response.content else 'EMPTY'}")

        result = extract_json_from_response(response.content)
        return {
            "headlines": result.get("headlines", []),
            "tot_metadata": {"fallback_used": True}
        }

    except Exception as e:
        logger.error(f"Error in direct generation: {e}")
        raise RuntimeError(f"Direct headline generation failed: {str(e)}")

@tool(
    "advanced_headline_generator",
    description="Advanced headline generator using Tree of Thoughts methodology and sophisticated prompts from master.py",
    args_schema=HeadlineGeneratorInputSchema,
)
def advanced_headline_generator(
    campaign_description: str,
    primary_objective: str = "drive_sales",
    brand_tone: str = "professional",
    use_tree_of_thoughts: bool = True
) -> Dict[str, Any]:
    """Tool wrapper for advanced headline generator"""
    return advanced_headline_generator_impl(
        campaign_description=campaign_description,
        primary_objective=primary_objective,
        brand_tone=brand_tone,
        use_tree_of_thoughts=use_tree_of_thoughts
    )

# Also expose the implementation function for direct calling
advanced_headline_generator_func = advanced_headline_generator_impl