"""
Generate Sketch Description Tool
Converts campaign concepts into detailed visual descriptions for image generation.

This tool uses LLM to analyze campaign concepts and extract visual specifications,
creating comprehensive descriptions that can be used to generate marketing images.
"""

from pydantic import BaseModel, Field
from typing import Optional, Annotated
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import InjectedToolCallId
from utils.sketch_generator import generate_sketch_description
from utils.logger_config import logger


class GenerateSketchDescriptionInput(BaseModel):
    """Input schema for generating sketch descriptions"""
    
    concept_markdown: str = Field(
        description="The campaign concept in markdown format. This should include visual specifications, copy, art direction, and any other relevant creative details."
    )
    provider: Optional[str] = Field(
        default=None,
        description="AI provider to use for generation (openai, anthropic, google). Defaults to openai if not specified."
    )
    model: Optional[str] = Field(
        default=None,
        description="Specific model to use. If not specified, uses the default text model from the selected provider."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "generate_sketch_description",
    description="""
Generate a detailed visual description from a campaign concept for image generation.

**MANDATORY STEP - NEVER SKIP**: When user asks to visualize or create images from a campaign concept, you MUST use this tool FIRST before calling generate_sketch_image.

**CRITICAL**: This tool is REQUIRED before image generation. DO NOT call generate_sketch_image directly with a campaign concept - it needs a visual description from this tool.

This tool analyzes campaign concepts (especially JSON concepts from generate_campaign_concept) and extracts ALL visual specifications to create comprehensive descriptions suitable for image generation. It identifies:
- Main visual elements and hero imagery from creativeExecutions
- Visual style and aesthetic from design sections  
- Copy/text elements (headlines, subheadlines, CTAs) and their placement
- Composition, colors, mood, and atmosphere
- Art direction details (scene, framing, key objects, layout)

**Input format**: The concept_markdown parameter should be:
- A JSON campaign concept (from generate_campaign_concept tool) - this tool will parse it automatically, OR
- A markdown-formatted campaign concept with sections like "The Brand Icon", "The Look", "Hero Execution", "The Copy"

**Use this tool when**:
- User asks to "visualize this concept" or "create images for this campaign"
- You have a campaign concept (especially JSON from generate_campaign_concept) and need to visualize it
- You want to convert structured campaign concepts into image-ready descriptions
- You need detailed visual specifications for marketing materials before generating images

**The tool returns**:
- A JSON string with two fields:
  - reasoning: Explanation of which visual elements were identified and why (for your reference only)
  - sketch_visual_description: Complete visual description ready for image generation (THIS IS WHAT YOU NEED TO EXTRACT)

**CRITICAL EXTRACTION STEP**:
After calling this tool, you MUST:
1. Parse the JSON response (it's a JSON string)
2. Extract ONLY the "sketch_visual_description" field value (this is a string)
3. Pass ONLY that extracted string to generate_sketch_image (do NOT pass the full JSON, do NOT pass the reasoning field)

**Required workflow (MANDATORY)**:
1. User provides campaign concept (JSON or markdown)
2. Call generate_sketch_description with the concept → Get JSON response like: {"reasoning": "...", "sketch_visual_description": "..."}
3. Parse the JSON and extract ONLY the "sketch_visual_description" field value (a string)
4. Call generate_sketch_image with ONLY that extracted visual description string → Create the actual image

**DO NOT skip step 2** - always use generate_sketch_description before generate_sketch_image.
**DO NOT call generate_sketch_image directly with a campaign concept** - it requires a visual description from this tool.
**DO NOT pass the full JSON response to generate_sketch_image** - extract only the "sketch_visual_description" field value.
""",
    args_schema=GenerateSketchDescriptionInput,
)
async def generate_sketch_description_tool(
    concept_markdown: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> str:
    """
    Generate a visual sketch description from a campaign concept.
    
    This tool uses LLM to analyze campaign concepts and extract visual specifications,
    creating detailed descriptions that can be used to generate marketing images.
    
    Args:
        concept_markdown: Campaign concept in markdown format
        config: Runtime configuration (contains canvas_id, session_id)
        tool_call_id: Injected tool call identifier
        provider: AI provider (openai, anthropic, google)
        model: Specific model name
        
    Returns:
        JSON string with reasoning and sketch_visual_description
    """
    try:
        logger.info(f"🎨 Generating sketch description for concept (length: {len(concept_markdown)} chars)")
        
        # Get context from config
        ctx = config.get('configurable', {})
        canvas_id = ctx.get('canvas_id', '')
        session_id = ctx.get('session_id', '')
        
        logger.info(f"🎨 Canvas ID: {canvas_id}, Session ID: {session_id}")
        
        # Handle JSON input - if concept_markdown is JSON, convert to markdown format
        import json
        processed_concept = concept_markdown
        
        # Try to parse as JSON first
        try:
            concept_json = json.loads(concept_markdown.strip())
            # Convert JSON concept to markdown format for better LLM processing
            if isinstance(concept_json, dict):
                markdown_parts = []
                
                # Add goal and guardrails
                if "goalAndGuardrails" in concept_json:
                    markdown_parts.append(f"## Goal and Guardrails\n{concept_json['goalAndGuardrails']}\n")
                
                # Add human truth
                if "humanTruth" in concept_json:
                    markdown_parts.append(f"## Human Truth\n{concept_json['humanTruth']}\n")
                
                # Add pattern break
                if "patternBreak" in concept_json:
                    markdown_parts.append(f"## Pattern Break\n{concept_json['patternBreak']}\n")
                
                # Add rationale
                if "rationale" in concept_json:
                    markdown_parts.append(f"## Rationale\n{concept_json['rationale']}\n")
                
                # Add creative executions
                if "creativeExecutions" in concept_json:
                    markdown_parts.append("## Creative Executions\n")
                    executions = concept_json["creativeExecutions"]
                    
                    # Add static social post
                    if "staticSocialPost" in executions:
                        post = executions["staticSocialPost"]
                        markdown_parts.append("### Static Social Post\n")
                        if "headline" in post:
                            markdown_parts.append(f"**Headline:** {post['headline']}\n")
                        if "subheadline" in post:
                            markdown_parts.append(f"**Subheadline:** {post['subheadline']}\n")
                        if "design" in post:
                            design = post["design"]
                            markdown_parts.append("**Design:**\n")
                            for key, value in design.items():
                                markdown_parts.append(f"- {key}: {value}\n")
                        if "cta" in post:
                            markdown_parts.append(f"**CTA:** {post['cta']}\n")
                    
                    # Add OOH
                    if "ooh" in executions:
                        ooh = executions["ooh"]
                        markdown_parts.append("### OOH\n")
                        if "headline" in ooh:
                            markdown_parts.append(f"**Headline:** {ooh['headline']}\n")
                        if "subheadline" in ooh:
                            markdown_parts.append(f"**Subheadline:** {ooh['subheadline']}\n")
                        if "design" in ooh:
                            design = ooh["design"]
                            markdown_parts.append("**Design:**\n")
                            for key, value in design.items():
                                markdown_parts.append(f"- {key}: {value}\n")
                
                processed_concept = "\n".join(markdown_parts)
                logger.info(f"✅ Converted JSON concept to markdown format ({len(processed_concept)} chars)")
        except (json.JSONDecodeError, ValueError):
            # Not JSON, use as-is (already markdown)
            logger.info("📝 Concept is already in markdown format, using as-is")
        
        # Call the sketch generator utility
        result = await generate_sketch_description(
            concept_markdown=processed_concept,
            provider=provider,
            model=model,
            temperature=0.7,
        )
        
        # Format result as JSON string for return
        result_json = json.dumps(result, indent=2, ensure_ascii=False)
        
        logger.info(f"✅ Sketch description generated successfully ({len(result['sketch_visual_description'])} chars)")
        
        return result_json
        
    except Exception as e:
        logger.exception(f"❌ Error generating sketch description: {e}")
        return f"Error generating sketch description: {str(e)}"

