"""
Generate Campaign Concept Tool
Generates structured campaign concepts using persuasion techniques (replicates content-studio's persuader flow).

This tool:
1. Gets relevant persuasion techniques from book consultant
2. Uses techniques + user prompt to generate structured campaign concept
3. Returns concept in JSON format ready for visualization
"""

from pydantic import BaseModel, Field
from typing import Optional, Annotated
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import InjectedToolCallId
from utils.campaign_concept_generator import generate_campaign_concept, generate_campaign_concept_markdown
from utils.logger_config import logger


class GenerateCampaignConceptInput(BaseModel):
    """Input schema for generating campaign concepts"""
    
    user_prompt: str = Field(
        description="The campaign brief or user's request. This will be analyzed to find relevant persuasion techniques and generate a structured campaign concept."
    )
    provider: Optional[str] = Field(
        default=None,
        description="AI provider to use for generation (openai, anthropic, google). Defaults to openai if not specified."
    )
    model: Optional[str] = Field(
        default=None,
        description="Specific model to use. If not specified, uses the default text model from the selected provider."
    )
    max_chapters: Optional[int] = Field(
        default=5,
        description="Maximum number of persuasion technique chapters to consult (default: 5). Only used for 'persuader' persona. Higher values provide more comprehensive but slower responses."
    )
    persona: Optional[str] = Field(
        default="persuader",
        description="Persona to use for campaign concept generation. Options: 'persuader' (psychology-based, uses book consultant), 'bernbacher' (creative, rebellious), 'ogilvinator' (strategic, benefit-focused), 'word_player' (typography-focused), 'storyteller' (warm, empathetic), 'scrollbreaker' (performance-focused), 'lifestyle' (day-to-day lifestyle). Default: 'persuader'."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_campaign_concept",
    description="""
    **MANDATORY TOOL - USE THIS INSTEAD OF WRITING CAMPAIGN CONCEPTS MANUALLY**

    Generate a structured campaign concept using persona-specific creative approaches.

    **IMPORTANT: This tool generates ONE campaign concept at a time.**
    - If user asks for "3 variations" or "multiple concepts", generate ONE concept using the selected persona
    - To get multiple variations, call this tool multiple times with different personas
    - Each call generates a single, complete campaign concept

    **CRITICAL: You MUST use this tool when:**
    - User provides a campaign brief (e.g., "Create a campaign for...", "Generate campaign concept for...")
    - User provides campaign details or asks for a campaign concept
    - User says "Here's a complete campaign concept..." or provides campaign information
    - **DO NOT write campaign concepts manually in markdown - ALWAYS call this tool**

This tool supports multiple creative personas, each with a unique approach:
- "persuader" (default): Uses book consultant for psychology-based concepts with proven persuasion techniques
- "bernbacher": Creative, rebellious strategist focused on surprising human truths
- "ogilvinator": Strategic, benefit-focused architect inspired by David Ogilvy
- "word_player": Typography-focused copy master, words are the hero
- "storyteller": Warm, empathetic storyteller focused on brand mythos
- "scrollbreaker": Performance-focused attention surgeon optimized for social metrics
- "lifestyle": Day-to-day lifestyle strategist focused on authentic representation

**PERSONA DETECTION**: If the user's message contains <template>persona_XXX</template>, automatically extract and use that persona.

The generated concept includes:
- goalAndGuardrails: Business objective and target audience
- humanTruth: Core emotional tension/pain point
- patternBreak: Scroll-stopping visual/headline combination
- rationale: Strategic thinking
- creativeExecutions: Full campaign details (headline, design, CTA)

**FORBIDDEN: DO NOT write campaign concepts manually. DO NOT create "Campaign Concept Title", "Core Purpose", etc. in markdown. ALWAYS call this tool.**

The concept can then be used with generate_sketch_description to create visual descriptions.

Example workflow:
1. User: "Create a campaign for Deriv trading platform" (with persona template selected)
2. **IMMEDIATELY call generate_campaign_concept** → Gets structured concept with persona-specific approach
3. Call generate_sketch_description with the concept → Gets visual description
4. Call generate_sketch_image → Creates the actual image
""",
    args_schema=GenerateCampaignConceptInput,
)
async def generate_campaign_concept_tool(
    user_prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    provider: Optional[str] = None,
    model: Optional[str] = None,
    max_chapters: Optional[int] = 5,
    persona: Optional[str] = "persuader",
) -> str:
    """
    Generate a structured campaign concept using persona-specific approach.
    
    This tool supports multiple creative personas:
    - 'persuader': Uses book consultant for psychology-based concepts (default)
    - 'bernbacher': Creative, rebellious strategist
    - 'ogilvinator': Strategic, benefit-focused architect
    - 'word_player': Typography-focused copy master
    - 'storyteller': Warm, empathetic storyteller
    - 'scrollbreaker': Performance-focused attention surgeon
    - 'lifestyle': Day-to-day lifestyle strategist
    
    Args:
        user_prompt: Campaign brief or user's request
        config: Runtime configuration (contains canvas_id, session_id)
        tool_call_id: Injected tool call identifier
        provider: AI provider (openai, anthropic, google)
        model: Specific model name
        max_chapters: Maximum chapters to consult (default: 5, only for persuader persona)
        persona: Persona to use (default: "persuader")
        
    Returns:
        JSON string with structured campaign concept
    """
    try:
        logger.info(f"🎯 Generating campaign concept with persona '{persona}' for: {user_prompt[:100]}...")
        
        # Get context from config
        ctx = config.get('configurable', {})
        canvas_id = ctx.get('canvas_id', '')
        session_id = ctx.get('session_id', '')
        
        # Extract persona from template if present in user_prompt
        import re
        # Remove all template-related tags from user_prompt before processing
        # These are metadata and shouldn't be part of the actual prompt
        cleaned_prompt = user_prompt
        template_match = re.search(r'<template>(persona_\w+)</template>', user_prompt, re.IGNORECASE)
        if template_match:
            template_id = template_match.group(1)
            # Extract persona name from template_id (e.g., "persona_bernbacher" -> "bernbacher")
            extracted_persona = template_id.replace("persona_", "").lower()
            if extracted_persona in ["bernbacher", "ogilvinator", "word_player", "storyteller", "scrollbreaker", "lifestyle", "persuader"]:
                persona = extracted_persona
                logger.info(f"🎭 Detected persona template '{template_id}', using persona: '{persona}'")
        
        # Remove all template metadata tags from the prompt
        cleaned_prompt = re.sub(r'<template>[^<]*</template>\s*', '', cleaned_prompt, flags=re.IGNORECASE)
        cleaned_prompt = re.sub(r'<template_name>[^<]*</template_name>\s*', '', cleaned_prompt, flags=re.IGNORECASE)
        cleaned_prompt = re.sub(r'<template_model>[^<]*</template_model>\s*', '', cleaned_prompt, flags=re.IGNORECASE)
        cleaned_prompt = re.sub(r'<negative_prompt>[^<]*</negative_prompt>\s*', '', cleaned_prompt, flags=re.IGNORECASE)
        cleaned_prompt = cleaned_prompt.strip()
        
        # Use cleaned prompt for generation
        user_prompt = cleaned_prompt
        
        logger.info(f"🎯 Canvas ID: {canvas_id}, Session ID: {session_id}, Persona: {persona}")
        
        # Generate the campaign concept
        concept_dict = await generate_campaign_concept(
            user_prompt=user_prompt,
            provider=provider,
            model=model,
            max_concurrency=max_chapters,
            persona=persona,
        )
        
        # Convert to JSON string for return
        import json
        result_json = json.dumps(concept_dict, indent=2, ensure_ascii=False)
        
        logger.info(f"✅ Campaign concept generated successfully ({len(result_json)} chars)")
        
        return result_json
        
    except Exception as e:
        logger.exception(f"❌ Error generating campaign concept: {e}")
        return f"Error generating campaign concept: {str(e)}"

