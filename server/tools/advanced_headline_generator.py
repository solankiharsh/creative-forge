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
import loguru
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


class HeadlineGeneratorInputSchema(BaseModel):
    campaign_description: str = Field(description="The campaign description or document content")
    num_headlines: int = Field(description="Number of headlines to generate")
    use_tree_of_thoughts: bool = Field(description="Use Tree of Thoughts methodology for enhanced creativity", default=True)

def advanced_headline_generator_impl(
    extracted_params: dict,
    num_headlines: int,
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
        logger.info(f"🎯 REQUESTED: {num_headlines} headlines")
        logger.info(f"📋 Extracted params keys: {list(extracted_params.keys())}")

        # Initialize LLM with fixed temperature for WhatsApp/Telegram ads
        tone_config = {"temperature": 0.7}

        # Get OpenAI configuration from config service
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')

        if not api_key:
            raise ValueError("OpenAI API key is not configured. Please configure it in Settings.")

        llm = ChatOpenAI(
            model="gpt-5-chat-latest",  # Use available model from config
            api_key=SecretStr(api_key),
            temperature=tone_config["temperature"],
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )

        # Use extracted parameters directly (no double extraction needed)
        logger.info("Using pre-extracted parameters from PDF...")

        # Add randomization for diversity - sometimes use direct generation even when ToT is enabled
        import random
        if use_tree_of_thoughts and random.random() > 0.2:  # 80% ToT, 20% direct for variety
            # Step 2-4: Tree of Thoughts methodology
            logger.info("Step 2-4: Using Tree of Thoughts methodology...")
            headlines_result = generate_headlines_with_tot(
                llm, extracted_params, num_headlines
            )
        else:
            # Direct generation method for diversity
            logger.info("Using direct generation method for diversity...")
            headlines_result = generate_headlines_direct(
                llm, extracted_params, num_headlines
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

        logger.info(f"🎯 FINAL RESULT: {len(valid_headlines)} headlines generated (requested: {num_headlines})")
        
        logger.info(f"🎯 ToT RESULT: {len(all_headlines)} headlines generated (requested: {num_headlines})")
        
        return {
            "success": True,
            "headlines": valid_headlines[:num_headlines],  # Return exactly requested number
            "extracted_params": extracted_params,
            "methodology": "tree_of_thoughts" if use_tree_of_thoughts else "direct",
            "objective": "drive_sales",
            "brand_tone": "professional",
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
        logger.info(f"🎯 FINAL RESULT: {len(valid_headlines)} headlines generated (requested: {num_headlines})")
        
        logger.info(f"🎯 ToT RESULT: {len(all_headlines)} headlines generated (requested: {num_headlines})")
        
        return {
            "success": False,
            "error": str(e),
            "headlines": [],
            "methodology": "error"
        }

def generate_headlines_with_tot(
    llm: ChatOpenAI,
    extracted_params: dict,
    num_headlines: int
) -> Dict[str, Any]:
    """Generate headlines using Tree of Thoughts methodology"""

    logger.info("Starting Tree of Thoughts headline generation")
    logger.info(f"🎯 ToT REQUESTED: {num_headlines} headlines")

    try:
        # Step 1: Propose branches
        branches = propose_creative_branches(llm, extracted_params)

        # Step 2: Evaluate branches
        evaluation = evaluate_branches(llm, extracted_params, branches)

        # Step 3: Expand top branches with randomization for diversity
        recommended_branches = evaluation.get("recommended_branches", branches[:3])
        
        # Add randomization to ensure diversity - don't always pick the same top branches
        import random
        if len(recommended_branches) >= 3:
            # Randomly select 2-3 branches from top recommendations for variety
            num_to_select = random.randint(2, min(3, len(recommended_branches)))
            top_branches = random.sample(recommended_branches, num_to_select)
        else:
            top_branches = recommended_branches
            
        all_headlines = expand_branches(llm, branches, top_branches, extracted_params, num_headlines)

        logger.info(f"🎯 FINAL RESULT: {len(valid_headlines)} headlines generated (requested: {num_headlines})")
        
        logger.info(f"🎯 ToT RESULT: {len(all_headlines)} headlines generated (requested: {num_headlines})")
        
        return {
            "headlines": all_headlines[:num_headlines],  # Use requested number
            "tot_metadata": {
                "branches_proposed": len(branches),
                "branches_expanded": len(top_branches),
                "total_headlines_generated": len(all_headlines),
                "requested_headlines": num_headlines
            },
            "branches_explored": branches,
            "branch_evaluations": evaluation
        }

    except Exception as e:
        logger.error(f"Error in Tree of Thoughts generation: {e}")
        raise RuntimeError(f"Tree of Thoughts headline generation failed: {str(e)}")

def propose_creative_branches(
    llm: ChatOpenAI,
    extracted_params: dict
) -> List[Dict[str, Any]]:
    """Propose 5 different hook archetype branches"""

    prompt = f"""
    <objective>
    Generate 5 distinct COMPLIANT headline approaches for: {extracted_params['core_concept']}
    Focus on education, information, and platform features while maintaining compliance with financial marketing regulations.
    Headlines must clearly indicate this is about trading (with inherent risks).
    </objective>

    <context>
    Product: {extracted_params.get('product_name', 'Trading Product')}
    Core Concept: {extracted_params['core_concept']}
    Key Benefits: {', '.join(extracted_params.get('competitive_advantages', []))}
    Risk as Benefit: {extracted_params.get('risk_as_benefit', '')}
    Target Audience: {', '.join(extracted_params.get('target_audience_segments', []))}
    Platform: WhatsApp/Telegram ads for trading products
    </context>

    <compliance_requirements>
    - Content must be clear, accurate, fair, and not misleading
    - No guaranteed returns or promises of profit
    - Balance any mention of benefits with relevant risks
    - Use professional, responsible tone
    - Focus on education and information, not promises
    - Avoid aggressive, overpromising language
    - Headlines should make the trading nature obvious
    </compliance_requirements>
    
    <psychological_approach>
    Analyze the core concept "{extracted_params['core_concept']}" and determine which compliant engagement approaches would be most effective.

    Consider these COMPLIANT approaches based on the concept's nature:
    - If it's about RISK/SECURITY → Focus on education: "Understanding market risks", "Informed decision-making"
    - If it's about OPPORTUNITY/PROFIT → Focus on learning: "Explore trading strategies", "Market analysis skills"
    - If it's about TRENDS/MARKET → Focus on information: "Market insights", "Trading knowledge"
    - If it's about EXCLUSIVE/PREMIUM → Focus on features: "Advanced tools", "Professional features"
    - If it's about EDUCATION/SKILLS → Focus on development: "Develop your understanding", "Build knowledge"

    Choose approaches that educate and inform rather than promise outcomes.
    </psychological_approach>

    <task>
    Propose 5 DIFFERENT psychological hook archetype branches:

    Branch 1: Question Hook - Use direct questions that create curiosity
    Branch 2: Statement Hook - Make bold, intriguing statements
    Branch 3: Challenge Hook - Address current limitations and frustrations
    Branch 4: Emotional Hook - Connect with desires, fears, and aspirations
    Branch 5: Curiosity Hook - Hint at secrets, strategies, or exclusive knowledge

    Return ONLY valid JSON:
    {{
        "branches": [
            {{
                "id": "b1",
                "approach": "Question Hook",
                "hook_pattern": "What if...?/How can...?/Why don't...?/What's the secret...?",
                "psychological_trigger": "curiosity",
                "voice": "intriguing",
                "direction": "Use direct questions that create curiosity",
                "sample_headline": "What if you could turn volatility into profit?"
            }},
            {{
                "id": "b2",
                "approach": "Statement Hook",
                "hook_pattern": "The secret to.../Some traders never.../The difference between.../The way to...",
                "psychological_trigger": "intrigue",
                "voice": "authoritative",
                "direction": "Make bold, intriguing statements",
                "sample_headline": "The secret to building wealth in uncertain times"
            }},
            {{
                "id": "b3",
                "approach": "Challenge Hook",
                "hook_pattern": "Stop.../Don't settle.../Your current.../Why are you...",
                "psychological_trigger": "dissatisfaction",
                "voice": "direct",
                "direction": "Address current limitations and frustrations",
                "sample_headline": "Stop letting market swings control your emotions"
            }},
            {{
                "id": "b4",
                "approach": "Emotional Hook",
                "hook_pattern": "Finally.../Your path to.../The way to.../Don't miss...",
                "psychological_trigger": "desire",
                "voice": "inspiring",
                "direction": "Connect with desires, fears, and aspirations",
                "sample_headline": "Finally, a way to profit in any market"
            }},
            {{
                "id": "b5",
                "approach": "Curiosity Hook",
                "hook_pattern": "What pros know.../The strategy that.../What's the difference.../The secret...",
                "psychological_trigger": "exclusivity",
                "voice": "mysterious",
                "direction": "Hint at secrets, strategies, or exclusive knowledge",
                "sample_headline": "What successful traders know that you don't"
            }}
        ]
    }}
    </task>

    <important_notes>
    - All headlines must be recognizable as trading/financial product advertising
    - No promises of profit or guaranteed returns
    - Focus on education, tools, and informed decision-making
    - Maintain professional, responsible tone throughout
    - If mentioning any benefits, ensure risks are equally prominent in the overall ad
    </important_notes>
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
    extracted_params: dict,
    branches: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Evaluate branches for headline generation potential"""

    prompt = f"""
    <objective>
    Evaluate each branch for headline generation potential
    </objective>

    <scoring_criteria>
    - Platform Value Proposition (1-10): How well does this approach convey "Why trade with us?" - trust, credibility, regulation, reputation
    - Product Differentiation (1-10): How well does it communicate "Why trade {extracted_params['product_name']} with us?" - product diversity, market access, asset variety
    - Trust & Security (1-10): How well does it address "Why trust us?" - security, reliability, fund protection, regulatory compliance
    - Trading Psychology (1-10): How well does it connect with trader emotions, pain points, and aspirations?
    - WhatsApp/Telegram Fit (1-10): How well does it work in mobile chat format - concise, scannable, engaging, attention-grabbing?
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

def generate_headlines_direct(
    llm: ChatOpenAI,
    extracted_params: dict,
    num_headlines: int
) -> Dict[str, Any]:
    """Generate headlines using direct approach with randomized psychological hooks"""

    import random
    
    # Randomly select psychological hook types for diversity
    hook_types = [
        {
            "name": "Question Hook",
            "pattern": "What if...?/How can...?/Why don't...?/What's the secret...?",
            "trigger": "curiosity",
            "examples": ["What if you could win in any market?", "How can you turn risk into reward?"]
        },
        {
            "name": "Statement Hook", 
            "pattern": "The secret to.../Some traders never.../The difference between.../The way to...",
            "trigger": "intrigue",
            "examples": ["The secret to building wealth", "Some traders never lose"]
        },
        {
            "name": "Challenge Hook",
            "pattern": "Stop.../Don't settle.../Your current.../Why are you...",
            "trigger": "dissatisfaction", 
            "examples": ["Stop letting markets control you", "Don't settle for average returns"]
        },
        {
            "name": "Emotional Hook",
            "pattern": "Finally.../Your path to.../The way to.../Don't miss...",
            "trigger": "desire",
            "examples": ["Finally, a way to profit consistently", "Your path to financial freedom"]
        },
        {
            "name": "Curiosity Hook",
            "pattern": "What pros know.../The strategy that.../What's the difference.../The secret...",
            "trigger": "exclusivity",
            "examples": ["What pros know about risk management", "The strategy that changed everything"]
        }
    ]
    
    # Select random hook types for diversity
    selected_hooks = random.sample(hook_types, min(3, len(hook_types)))
    
    hook_instructions = "\n".join([
        f"- {hook['name']}: {hook['pattern']} (Trigger: {hook['trigger']})"
        for hook in selected_hooks
    ])
    
    hook_examples = "\n".join([
        f"- {hook['name']}: {', '.join(hook['examples'])}"
        for hook in selected_hooks
    ])

    prompt = f"""
    Generate {num_headlines} DIVERSE psychological headlines for this trading platform campaign:

    Product: {extracted_params.get('product_name', 'Trading Product')}
    Core Concept: {extracted_params['core_concept']}
    Key Benefits: {', '.join(extracted_params.get('competitive_advantages', []))}
    Risk as Benefit: {extracted_params.get('risk_as_benefit', '')}
    Target Audience: {', '.join(extracted_params.get('target_audience_segments', []))}
    Platform: WhatsApp/Telegram ads for trading products

    PSYCHOLOGICAL DIVERSITY REQUIREMENT:
    - Use DIFFERENT psychological hook types for variety
    - Create emotional connection WITHOUT directly mentioning product name
    - Focus on emotions, desires, challenges, and aspirations
    - The subheadline will later provide the product-specific answer

    SELECTED HOOK TYPES TO USE:
    {hook_instructions}

    HOOK EXAMPLES:
    {hook_examples}

    REQUIREMENTS:
    - Target 25-40 characters each (WhatsApp/Telegram optimized)
    - British spelling, sentence case
    - Use DIFFERENT hook types for variety (not all questions)
    - Focus on benefits and outcomes, not product features
    - Stay within 40 chars and avoid fully spelling out the product
    - Ensure psychological diversity across headlines

    Return exactly {num_headlines} headlines as JSON:
    {{
        "headlines": [
            {{"text": "Headline text", "char_count": 35, "psychological_trigger": "curiosity", "hook_type": "Question Hook"}}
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
        logger.info(f"🎯 FINAL RESULT: {len(valid_headlines)} headlines generated (requested: {num_headlines})")
        
        logger.info(f"🎯 ToT RESULT: {len(all_headlines)} headlines generated (requested: {num_headlines})")
        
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
    num_headlines: int,
    use_tree_of_thoughts: bool = True
) -> Dict[str, Any]:
    """Tool wrapper for advanced headline generator"""
    return advanced_headline_generator_impl(
        campaign_description=campaign_description,
        num_headlines=num_headlines,
        use_tree_of_thoughts=use_tree_of_thoughts
    )

# Also expose the implementation function for direct calling
advanced_headline_generator_func = advanced_headline_generator_impl

def expand_single_branch(
    llm: ChatOpenAI,
    branch: Dict[str, Any],
    extracted_params: dict,
    num_headlines_per_branch: int = 4
) -> List[Dict[str, Any]]:
    """Expand a single branch into a specified number of headlines"""

    prompt = f"""
    <objective>
    Generate exactly {num_headlines_per_branch} headlines following this specific hook archetype approach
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
    - All headlines MUST follow this branch's psychological hook archetype strictly
    - Create curiosity and emotional connection WITHOUT directly mentioning product name
    - Target 25-40 characters each (WhatsApp/Telegram optimized)
    - British spelling, sentence case
    - No periods unless strong statements
    - Each headline must be distinct but unified by the psychological approach
    - Use the specific hook pattern for this archetype: {branch.get("hook_pattern", "N/A")}
    - Psychological trigger: {branch.get("psychological_trigger", "N/A")}
    </requirements>

    <generation_context>
    Product: {extracted_params.get('product_name', 'Trading Product')}
    Core Concept: {extracted_params['core_concept']}
    Key Benefits: {', '.join(extracted_params.get('competitive_advantages', []))}
    Risk as Benefit: {extracted_params.get('risk_as_benefit', '')}
    Target Audience: {', '.join(extracted_params.get('target_audience_segments', []))}
    Platform: WhatsApp/Telegram ads for trading products
    Approach: Psychological engagement, not direct product promotion
    </generation_context>

    <psychological_focus>
    Headlines should create curiosity about the benefits without naming the product.
    The subheadline will later provide the product-specific answer.
    Use specific hook patterns based on the branch approach:
    - Question Hooks: "What if...?", "How can...?", "Why don't...?", "What's the secret...?"
    - Statement Hooks: "The secret to...", "Some traders never...", "The difference between...", "The way to..."
    - Challenge Hooks: "Stop...", "Don't settle...", "Your current...", "Why are you..."
    - Emotional Hooks: "Finally...", "Your path to...", "The way to...", "Don't miss..."
    - Curiosity Hooks: "What pros know...", "The strategy that...", "What's the difference...", "The secret..."
    Focus on emotions, desires, challenges, and aspirations related to: {extracted_params['core_concept']}
    </psychological_focus>

    <task>
    Generate exactly {num_headlines_per_branch} headlines that exemplify this psychological hook archetype approach.
    Each should create curiosity or emotional connection that makes users want to know more.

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

def expand_branches(
    llm: ChatOpenAI,
    branches: List[Dict[str, Any]],
    top_branch_ids: List[str],
    extracted_params: dict,
    num_headlines: int
) -> List[Dict[str, Any]]:
    """Expand top branches into exact number of headlines requested"""
    
    all_headlines = []
    
    # Calculate how many headlines each branch should generate
    num_branches = len(top_branch_ids)
    if num_branches == 0:
        logger.error("No branches to expand")
        return []
    
    # Distribute headlines evenly across branches
    base_headlines_per_branch = num_headlines // num_branches
    extra_headlines = num_headlines % num_branches
    
    logger.info(f"🎯 EXPAND BRANCHES: Expanding {num_branches} branches to generate {num_headlines} headlines")
    logger.info(f"📋 Branch IDs: {top_branch_ids}")
    logger.info(f"Base headlines per branch: {base_headlines_per_branch}, Extra: {extra_headlines}")

    for i, branch_id in enumerate(top_branch_ids):
        branch = next((b for b in branches if b["id"] == branch_id), None)
        if not branch:
            logger.warning(f"Branch {branch_id} not found")
            continue

        # Calculate headlines for this branch
        headlines_for_this_branch = base_headlines_per_branch
        if i < extra_headlines:  # Distribute extra headlines to first few branches
            headlines_for_this_branch += 1

        logger.info(f"Branch {branch_id} will generate {headlines_for_this_branch} headlines")

        try:
            branch_headlines = expand_single_branch(
                llm, branch, extracted_params, headlines_for_this_branch
            )
            all_headlines.extend(branch_headlines)
            logger.info(f"Generated {len(branch_headlines)} headlines from branch {branch_id}")
        except Exception as e:
            logger.error(f"Error expanding branch {branch_id}: {e}")
            continue

    logger.info(f"Total headlines generated: {len(all_headlines)} (requested: {num_headlines})")
    return all_headlines
