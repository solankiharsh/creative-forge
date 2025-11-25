"""
Campaign Concept Generator Utility
Replicates content-studio's persuader agent flow to generate campaign concepts.

This module:
1. Gets relevant persuasion techniques from book consultant
2. Structures a prompt with techniques and user context
3. Calls LLM to generate structured campaign concept
4. Returns concept in markdown format ready for sketch generation
"""

import asyncio
import json
import re
from pathlib import Path
from typing import Optional, Dict, Any

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import SecretStr

from services.config_service import config_service
from utils.book_consultant import generate_techniques
from utils.json_parsing import parse_json_response, dump_structured_output
from utils.logger_config import logger

# Prompts directory
PROMPTS_DIR = Path(__file__).parent.parent / "prompts" / "persuader"


async def _call_llm_for_concept(
    *,
    provider: str,
    model: str,
    messages: list,
    semaphore: Optional[asyncio.Semaphore] = None,
    temperature: float = 0,
) -> str:
    """
    Call LLM provider for campaign concept generation.
    
    Args:
        provider: Provider name ("openai", "anthropic", "google")
        model: Model name
        messages: List of message dicts
        semaphore: Optional semaphore for rate limiting
        temperature: Temperature setting (default: 0 for structured output)
        
    Returns:
        Generated text response
        
    Raises:
        Exception: If LLM call fails
    """
    # Get provider config
    provider_config = config_service.app_config.get(provider, {})
    api_key = provider_config.get("api_key", "")
    base_url = provider_config.get("url", "")
    
    if not api_key:
        raise ValueError(f"API key not configured for provider: {provider}")
    
    # Create LLM instance based on provider
    if provider == "openai":
        llm = ChatOpenAI(
            model=model,
            api_key=SecretStr(api_key),
            temperature=temperature,
            base_url=base_url if base_url else None,
        )
    elif provider == "anthropic":
        llm = ChatAnthropic(
            model=model,
            api_key=api_key,
            temperature=temperature,
        )
    elif provider == "google":
        llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=temperature,
        )
    else:
        raise ValueError(f"Unsupported provider: {provider}")
    
    # Call LLM (with semaphore if provided)
    async def _call():
        response = await llm.ainvoke(messages)
        return response.content if hasattr(response, 'content') else str(response)
    
    if semaphore:
        async with semaphore:
            return await _call()
    else:
        return await _call()


async def _load_persona_template(persona: str) -> str:
    """
    Load persona-specific prompt template.
    
    First checks if it's a custom persona (from user templates in database),
    then falls back to predefined personas (from file system).
    
    Args:
        persona: Persona name (bernbacher, ogilvinator, word_player, storyteller, scrollbreaker, lifestyle, persuader, or custom persona key)
        
    Returns:
        Persona prompt template string
        
    Raises:
        FileNotFoundError: If persona template not found
    """
    # Try to load from database first (for custom personas)
    try:
        from services.db_service import db_service
        
        # Check if this is a custom persona template
        # Custom personas might have IDs like "persona_custom_maverick" or just be stored with persona key
        user_templates = await db_service.get_user_templates()
        
        # Look for persona templates
        for template in user_templates:
            template_id = template.get("id", "")
            workflow = template.get("workflow", {})
            canvas_data = template.get("canvas_data", {})
            
            # Handle both dict and JSON string canvas_data
            if isinstance(canvas_data, str):
                import json
                try:
                    canvas_data = json.loads(canvas_data)
                except:
                    canvas_data = {}
            
            workflow_data = canvas_data.get("workflow", {}) if isinstance(canvas_data, dict) else {}
            
            # Check if this template matches the persona
            template_persona = workflow_data.get("persona") or workflow.get("persona", "")
            
            # Check if template_id matches (e.g., "persona_custom_maverick" -> "custom_maverick")
            if template_id == f"persona_{persona}" or template_persona == persona:
                # Found custom persona - load prompt template from workflow
                persona_prompt = workflow_data.get("persona_prompt_template") or workflow.get("persona_prompt_template")
                if persona_prompt:
                    # SECURITY: Validate template string to prevent injection attacks
                    # Templates from database should be validated before use
                    from utils.template_security import validate_template_string
                    try:
                        validate_template_string(persona_prompt, allowed_placeholders=['user_prompt'])
                    except ValueError as e:
                        logger.error(f"❌ SECURITY: Unsafe custom persona template detected for '{persona}': {e}")
                        raise ValueError(f"Custom persona template contains unsafe patterns: {e}")
                    
                    logger.info(f"✅ Loaded custom persona template from database: {persona} ({len(persona_prompt)} chars)")
                    return persona_prompt
    except Exception as e:
        logger.warning(f"Could not load custom persona from database: {e}")
        # Fall back to file system
    
    # Fall back to predefined personas (from file system)
    persona_file_map = {
        "bernbacher": "bernbacher.md",
        "ogilvinator": "ogilvinator.md",
        "word_player": "word_player.md",
        "storyteller": "storyteller.md",
        "scrollbreaker": "scrollbreaker.md",
        "lifestyle": "lifestyle.md",
        "persuader": "system_prompt.md",  # Uses existing persuader template
    }
    
    file_name = persona_file_map.get(persona.lower())
    if not file_name:
        raise ValueError(f"Unknown persona: {persona}. Available predefined: {list(persona_file_map.keys())}. For custom personas, ensure they are created via the templates API.")
    
    # Load persona template from file system
    if persona.lower() == "persuader":
        # Use existing persuader template
        template_path = PROMPTS_DIR / file_name
    else:
        # Use persona-specific template (personas directory is sibling to prompts/persuader)
        personas_dir = PROMPTS_DIR.parent / "personas"
        template_path = personas_dir / file_name
    
    if not template_path.exists():
        raise FileNotFoundError(f"Persona template not found at {template_path}")
    
    template = template_path.read_text(encoding="utf-8")
    logger.info(f"✅ Loaded predefined persona template from file: {persona} ({len(template)} chars)")
    return template


async def _structure_final_prompt_async(user_context: str, techniques: str = "", persona: str = "persuader") -> str:
    """
    Structure the final prompt with user context and techniques.
    
    For "persuader" persona: Uses book consultant techniques
    For other personas: Uses persona-specific template without techniques
    
    Args:
        user_context: User's campaign brief
        techniques: Relevant persuasion techniques from book consultant (only for persuader)
        persona: Persona name (default: "persuader")
        
    Returns:
        Structured prompt ready for LLM
    """
    if persona.lower() == "persuader":
        # Use existing persuader flow with techniques
        system_prompt_path = PROMPTS_DIR / "system_prompt.md"
        
        if not system_prompt_path.exists():
            raise FileNotFoundError(f"System prompt not found at {system_prompt_path}")
        
        template = system_prompt_path.read_text(encoding="utf-8")
        
        # Replace the Context section
        context_pattern = r"(## Context \(user_prompt\))\s*\n+(---)"
        structured_prompt = re.sub(
            context_pattern,
            rf"\1\n\n{user_context}\n\n\2",
            template
        )
        
        # Replace the Techniques section
        techniques_pattern = r"(## Relevant Techniques \(techniques input\))\s*\n+(---)"
        structured_prompt = re.sub(
            techniques_pattern,
            rf"\1\n\n{techniques}\n\n\2",
            structured_prompt
        )
    else:
        # Use persona-specific template (now async to support custom personas from DB)
        template = await _load_persona_template(persona)
        
        # SECURITY: Validate template string to prevent injection attacks
        # Even though templates come from files/DB, we validate them as a defense-in-depth measure
        from utils.template_security import validate_template_string
        try:
            validate_template_string(template, allowed_placeholders=['user_prompt'])
        except ValueError as e:
            logger.error(f"❌ SECURITY: Unsafe persona template detected for '{persona}': {e}")
            raise ValueError(f"Persona template contains unsafe patterns: {e}")
        
        # Replace {user_prompt} placeholder using safe string replacement
        # Using .replace() is safe here because we've validated the template structure
        structured_prompt = template.replace("{user_prompt}", user_context)
    
    logger.info(f"Final prompt structured for persona '{persona}' ({len(structured_prompt)} chars)")
    return structured_prompt


async def generate_campaign_concept(
    *,
    user_prompt: str,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    semaphore: Optional[asyncio.Semaphore] = None,
    max_concurrency: int = 3,
    persona: str = "persuader",
) -> Dict[str, Any]:
    """
    Generate a campaign concept using persona-specific approach.
    
    For "persuader" persona:
    1. Gets relevant persuasion techniques from book consultant
    2. Structures prompt with techniques and user context
    3. Calls LLM to generate structured campaign concept
    
    For other personas:
    1. Loads persona-specific prompt template
    2. Structures prompt with user context
    3. Calls LLM to generate structured campaign concept
    
    Args:
        user_prompt: User's campaign brief
        provider: AI provider (default: "openai")
        model: Model name (default: from config)
        semaphore: Optional semaphore for rate limiting
        max_concurrency: Max concurrency for book consultant (default: 3, only for persuader)
        persona: Persona name (default: "persuader")
        
    Returns:
        Structured campaign concept dictionary
        
    Raises:
        Exception: If generation fails at any step
    """
    # Step 1: Get relevant persuasion techniques (only for persuader persona)
    techniques = ""
    if persona.lower() == "persuader":
        logger.info(f"📚 Getting relevant persuasion techniques for: {user_prompt[:100]}...")
        techniques = await generate_techniques(
            user_prompt=user_prompt,
            max_concurrency=max_concurrency,
        )
        logger.info(f"✅ Got techniques ({len(techniques)} chars)")
    else:
        logger.info(f"🎭 Using persona '{persona}' (no book consultant)")
    
    # Step 2: Structure the final prompt with techniques (if persuader) or persona template
    structured_prompt = await _structure_final_prompt_async(user_prompt, techniques, persona=persona)
    
    # Step 3: Get provider and model from config if not provided
    if not provider:
        provider = "openai"
    if not model:
        provider_config = config_service.app_config.get(provider, {})
        models = provider_config.get("models", {})
        text_models = [k for k, v in models.items() if v.get("type") == "text"]
        model = text_models[0] if text_models else "gpt-4.1"
    
    # Step 4: Call LLM with structured prompt
    logger.info(f"🤖 Generating campaign concept (provider: {provider}, model: {model})")
    messages = [
        {
            "role": "user",
            "content": structured_prompt
        }
    ]
    
    response_text = await _call_llm_for_concept(
        provider=provider,
        model=model,
        messages=messages,
        semaphore=semaphore,
        temperature=0,  # Low temperature for structured output
    )
    
    logger.info(f"✅ LLM response received ({len(response_text)} chars)")
    
    # Step 5: Parse structured JSON response
    try:
        concept_dict = parse_json_response(response_text, context="campaign concept generation")
        logger.info(f"✅ JSON parsed successfully, keys: {list(concept_dict.keys())}")
        
        # Step 6: Normalize persona-specific formats to standard schema
        concept_dict = _normalize_concept_to_standard_schema(concept_dict, persona)
        
        # Validate final structure
        required_keys = ["goalAndGuardrails", "humanTruth", "patternBreak", "rationale", "creativeExecutions"]
        missing_keys = [key for key in required_keys if key not in concept_dict]
        if missing_keys:
            logger.warning(f"⚠️ Missing required keys after normalization: {missing_keys}")
            # Try to fill in defaults
            for key in missing_keys:
                if key == "goalAndGuardrails":
                    concept_dict[key] = "Drive engagement and sign-ups through creative campaign messaging."
                elif key == "humanTruth":
                    concept_dict[key] = concept_dict.get("humanTruth", "")
                elif key == "patternBreak":
                    concept_dict[key] = concept_dict.get("patternBreak", "")
                elif key == "rationale":
                    concept_dict[key] = concept_dict.get("rationale", "")
                elif key == "creativeExecutions":
                    concept_dict[key] = concept_dict.get("creativeExecutions", {})
        
        logger.info(f"✅ Campaign concept parsed and normalized successfully")
        return concept_dict
    except Exception as e:
        logger.exception(f"❌ Failed to parse campaign concept: {e}")
        logger.error(f"Raw response (first 2000 chars): {response_text[:2000]}")
        # Try to extract JSON from the response more aggressively
        try:
            # Try to find JSON object in the response
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                logger.info("🔄 Attempting to parse extracted JSON...")
                extracted_json = json_match.group(0)
                concept_dict = json.loads(extracted_json)
                concept_dict = _normalize_concept_to_standard_schema(concept_dict, persona)
                logger.info("✅ Successfully parsed extracted JSON")
                return concept_dict
        except Exception as e2:
            logger.error(f"❌ Failed to extract JSON: {e2}")
        raise ValueError(f"Failed to parse campaign concept: {e}") from e


def _normalize_concept_to_standard_schema(concept_dict: Dict[str, Any], persona: str) -> Dict[str, Any]:
    """
    Normalize persona-specific JSON structures to the standard campaign concept schema.
    
    Standard schema:
    - goalAndGuardrails
    - humanTruth
    - patternBreak
    - rationale
    - creativeExecutions.staticSocialPost
    
    Persona-specific formats:
    - Bernbacher: humanTruth, rebelliousConcept, ahaMoment, visualAndVoice, emotionalResonance
    - Others: May have different structures
    
    Args:
        concept_dict: Parsed JSON dictionary (may be in persona-specific format)
        persona: Persona name used for generation
        
    Returns:
        Normalized dictionary matching standard schema
    """
    # Handle array of concepts FIRST (any persona might return this if user asked for multiple)
    # This must be checked before schema validation
    if isinstance(concept_dict, dict) and "concepts" in concept_dict:
        if isinstance(concept_dict["concepts"], list) and len(concept_dict["concepts"]) > 0:
            # Take the first concept from the array
            concept_dict = concept_dict["concepts"][0]
            logger.info("📦 Multiple concepts detected in response, using first concept")
        elif isinstance(concept_dict["concepts"], list) and len(concept_dict["concepts"]) == 0:
            logger.warning("⚠️ Empty concepts array, cannot normalize")
            raise ValueError("Empty concepts array in response")
        else:
            # concepts is not a list, might be a dict - try to use it directly
            logger.warning("⚠️ 'concepts' field is not a list, treating as single concept")
    
    # If it already matches standard schema, return as-is
    if all(key in concept_dict for key in ["goalAndGuardrails", "humanTruth", "patternBreak", "rationale", "creativeExecutions"]):
        logger.info("✅ Concept already matches standard schema")
        return concept_dict
    
    # Handle Bernbacher format
    if persona.lower() == "bernbacher":
        
        # Normalize Bernbacher format to standard schema
        # Handle both old format (rebelliousConcept, ahaMoment, etc.) and new format (standard schema)
        if "rebelliousConcept" in concept_dict or "ahaMoment" in concept_dict:
            # Old Bernbacher format - normalize it
            normalized = {
                "goalAndGuardrails": concept_dict.get("goalAndGuardrails", "Drive engagement and sign-ups through creative, rebellious messaging that challenges conventional trading approaches."),
                "humanTruth": concept_dict.get("humanTruth", ""),
                "patternBreak": f"Visual: {concept_dict.get('visualAndVoice', '')}. Headline: '{concept_dict.get('rebelliousConcept', '')}'",
                "rationale": f"{concept_dict.get('ahaMoment', '')} {concept_dict.get('emotionalResonance', '')}",
                "creativeExecutions": concept_dict.get("creativeExecutions", {})
            }
            
            # Ensure creativeExecutions has staticSocialPost
            if "staticSocialPost" not in normalized["creativeExecutions"]:
                # Try to construct from available data
                normalized["creativeExecutions"]["staticSocialPost"] = {
                    "headline": concept_dict.get("rebelliousConcept", ""),
                    "subheadline": "",
                    "design": {
                        "sceneAndEnvironment": "",
                        "framingAndPerspective": "",
                        "keyObjects": "",
                        "colorPaletteAndMood": "",
                        "layoutAndComposition": ""
                    },
                    "cta": ""
                }
        else:
            # Already in standard format or close to it
            normalized = {
                "goalAndGuardrails": concept_dict.get("goalAndGuardrails", ""),
                "humanTruth": concept_dict.get("humanTruth", ""),
                "patternBreak": concept_dict.get("patternBreak", ""),
                "rationale": concept_dict.get("rationale", ""),
                "creativeExecutions": concept_dict.get("creativeExecutions", {})
            }
        
        logger.info("✅ Normalized Bernbacher format to standard schema")
        return normalized
    
    # For other personas, try to map what we can
    normalized = {
        "goalAndGuardrails": concept_dict.get("goalAndGuardrails", ""),
        "humanTruth": concept_dict.get("humanTruth", ""),
        "patternBreak": concept_dict.get("patternBreak", ""),
        "rationale": concept_dict.get("rationale", ""),
        "creativeExecutions": concept_dict.get("creativeExecutions", {})
    }
    
    return normalized


async def generate_campaign_concept_markdown(
    *,
    user_prompt: str,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    semaphore: Optional[asyncio.Semaphore] = None,
    max_concurrency: int = 3,
) -> str:
    """
    Generate a campaign concept and return it as markdown (ready for sketch generation).
    
    This is a convenience wrapper that:
    1. Generates the structured concept
    2. Converts it to markdown format
    
    Args:
        user_prompt: User's campaign brief
        provider: AI provider (default: "openai")
        model: Model name (default: from config)
        semaphore: Optional semaphore for rate limiting
        max_concurrency: Max concurrency for book consultant (default: 3)
        
    Returns:
        Campaign concept in markdown format (ready for generate_sketch_description)
    """
    concept_dict = await generate_campaign_concept(
        user_prompt=user_prompt,
        provider=provider,
        model=model,
        semaphore=semaphore,
        max_concurrency=max_concurrency,
    )
    
    # Convert to markdown using dump_structured_output
    markdown = dump_structured_output(concept_dict)
    logger.info(f"✅ Campaign concept markdown generated ({len(markdown)} chars)")
    return markdown

