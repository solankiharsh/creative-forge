"""
Sketch Generation Utility Module
Generates visual descriptions from campaign concepts and creates images.

Adapted from content-studio for creative-forge-new.
"""

from __future__ import annotations

import asyncio
import json
from typing import Optional, Dict, Any, TypedDict

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import SecretStr

from services.config_service import config_service
from utils.json_parsing import parse_json_response, extract_json_from_response
from utils.logger_config import logger

# System prompt for the LLM
SYSTEM_PROMPT = """You are a visual interpreter who transforms advertising concepts into complete, image-ready visual descriptions for marketing materials.

Your task: Extract and synthesize ALL visual specifications from the concept document to create a comprehensive description of the final marketing ad as it should appear. Pay special attention to:
- "The Brand Icon" / "Visual Archetype" / "Hero Execution"
- "The Look" / "Visual Language" / "How It Looks"
- "The Copy in How it Looks"
- Specific visual metaphors, compositions, color palettes, style directions, and imagery
- Art direction notes (illustration vs. photography, mood, references)

Core principles:
- This is for a COMPLETE MARKETING AD - include both imagery AND copy as a unified visual
- Extract EVERY visual element that defines how the final ad should look
- Always include copy/headlines/text that are meant to appear in the advertisement itself
- Identify the PRIMARY/HERO visual concept (the main image) and supporting elements
- Use exact specifications given (colors, art style, composition, mood, specific imagery)
- Maintain the precise tone, aesthetic, and emotional quality specified
- If multiple visual ideas exist, identify which is the hero/primary execution
- Do not invent elements not mentioned, but add professional production details (lighting, angle, depth) that support the described vision

**CRITICAL OUTPUT REQUIREMENT:**
You MUST respond with ONLY a valid JSON object. Do NOT use markdown formatting, do NOT use code blocks, do NOT include any text outside the JSON.

Required JSON output format:
{
  "reasoning": "Identify which section(s) contain the hero visual concept, what the main visual elements are, what copy is included in the visual, what style/aesthetic is specified, and why this represents the core visual idea (4-6 sentences)",
  "sketch_visual_description": "Describe the final marketing advertisement as a complete scene - the main imagery, composition, copy placement, visual style, colors, mood, and atmosphere. This should read like a detailed creative brief for an image generator or designer (6-10 sentences, structured as: main subject/scene → style/aesthetic → copy/text elements → composition/layout → lighting/mood/details)"
}

**IMPORTANT**: Your response must be ONLY the JSON object, nothing else. No markdown, no code blocks, no explanations."""


# User prompt template
USER_PROMPT_TEMPLATE = """Concept to visualize:
{concept_markdown}

Your goal: Create a detailed visual description for the PRIMARY marketing advertisement described in this concept.

**IMPORTANT**: If the concept includes both "staticSocialPost" and "ooh" executions, prioritize the "staticSocialPost" execution for social media platforms. Only use the "ooh" execution if explicitly requested.

Step 1: Thoroughly read the entire concept, identifying:
- Where is the main/hero visual described? (Look for sections like "The Brand Icon," "Visual Archetype," "The Look," "Hero Execution")
- If the concept has "creativeExecutions" with "staticSocialPost" and "ooh", prioritize "staticSocialPost" for social media
- What copy/text should appear in this visual? (Look for "The Copy," headlines, supporting text)
- What is the specified visual style? (illustration, photography, art direction notes)
- What colors, mood, and aesthetic are defined?

Step 2: Synthesize these elements into a complete advertisement visual description that includes:
- The main imagery/scene
- The art style and aesthetic
- All copy/text elements and their placement
- The overall composition and mood
- Production details (lighting, atmosphere, depth)

Be comprehensive - this description will be used to generate the actual marketing image."""


class SketchDescription(TypedDict):
    """Visual sketch description output."""
    reasoning: str
    sketch_visual_description: str


# Pydantic model for structured output
from pydantic import BaseModel, Field

class SketchDescriptionModel(BaseModel):
    """Pydantic model for structured output"""
    reasoning: str = Field(description="Identify which section(s) contain the hero visual concept, what the main visual elements are, what copy is included in the visual, what style/aesthetic is specified, and why this represents the core visual idea (4-6 sentences)")
    sketch_visual_description: str = Field(description="Describe the final marketing advertisement as a complete scene - the main imagery, composition, copy placement, visual style, colors, mood, and atmosphere. This should read like a detailed creative brief for an image generator or designer (6-10 sentences)")


async def _call_llm_for_sketch(
    *,
    provider: str,
    model: str,
    messages: list,
    semaphore: Optional[asyncio.Semaphore] = None,
    temperature: float = 0.7,
) -> str:
    """
    Call LLM provider for sketch description generation.
    
    Args:
        provider: Provider name ("openai", "anthropic", "google")
        model: Model name
        messages: List of message dicts
        semaphore: Optional semaphore for rate limiting
        temperature: Temperature setting (default: 0.7)
        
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
    # Try to use structured output for OpenAI (if supported)
    use_structured_output = False
    if provider == "openai":
        try:
            # Try to use structured output with Pydantic model
            llm = ChatOpenAI(
                model=model,
                api_key=SecretStr(api_key),
                temperature=temperature,
                base_url=base_url if base_url else None,
            )
            # Check if model supports structured output (OpenAI models with JSON mode)
            if hasattr(llm, 'with_structured_output'):
                try:
                    structured_llm = llm.with_structured_output(SketchDescriptionModel)
                    use_structured_output = True
                    llm = structured_llm
                    logger.info("✅ Using structured output for sketch description")
                except Exception as e:
                    logger.debug(f"Structured output not available: {e}")
        except Exception as e:
            logger.warning(f"Could not use structured output: {e}")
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
        if use_structured_output:
            # Structured output returns Pydantic model directly
            response = await llm.ainvoke(messages)
            if isinstance(response, SketchDescriptionModel):
                return {
                    "reasoning": response.reasoning,
                    "sketch_visual_description": response.sketch_visual_description
                }
            return response
        else:
            # Regular output - returns text that needs parsing
            response = await llm.ainvoke(messages)
            return response.content if hasattr(response, 'content') else str(response)
    
    if semaphore:
        async with semaphore:
            return await _call()
    else:
        return await _call()


async def generate_sketch_description(
    *,
    concept_markdown: str,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    semaphore: Optional[asyncio.Semaphore] = None,
    temperature: float = 0.7,
) -> SketchDescription:
    """
    Generate a visual sketch description from a campaign concept.
    
    Args:
        concept_markdown: The campaign concept in markdown format
        provider: AI provider (default: "openai")
        model: Model name (default: from config)
        semaphore: Optional semaphore for rate limiting
        temperature: Temperature setting (default: 0.7)
        
    Returns:
        SketchDescription with reasoning and visual description
        
    Raises:
        ValueError: If generation fails or response is invalid
    """
    # Get provider and model from config if not provided
    if not provider:
        provider = "openai"
    if not model:
        provider_config = config_service.app_config.get(provider, {})
        models = provider_config.get("models", {})
        text_models = [k for k, v in models.items() if v.get("type") == "text"]
        model = text_models[0] if text_models else "gpt-4.1"
    
    user_prompt = USER_PROMPT_TEMPLATE.format(concept_markdown=concept_markdown)
    
    logger.info(f"Generating sketch description (provider: {provider}, model: {model})")
    
    try:
        # Get response from AI provider
        content = await _call_llm_for_sketch(
            provider=provider,
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            semaphore=semaphore,
            temperature=temperature,
        )
        
        if not content:
            raise ValueError("Empty response from API")
        
        # If content is already a dict (from structured output), use it directly
        if isinstance(content, dict):
            result = content
        else:
            # Parse JSON response using robust parsing utilities
            try:
                result = extract_json_from_response(content)
            except ValueError:
                # Fallback to parse_json_response
                try:
                    result = parse_json_response(content, context="sketch description generation")
                except Exception as parse_error:
                    logger.error(f"Failed to parse JSON: {parse_error}")
                    logger.error(f"Raw response: {content[:500]}")
                    # Try markdown parsing as last resort
                    from utils.json_parsing import _parse_markdown_to_json
                    markdown_result = _parse_markdown_to_json(content)
                    if markdown_result:
                        result = markdown_result
                    else:
                        raise
        
        # Validate and process the structured output
        if not isinstance(result, dict):
            raise ValueError(f"Expected dict, got {type(result)}")
        
        if "reasoning" not in result or "sketch_visual_description" not in result:
            raise ValueError(f"Missing required keys. Got: {list(result.keys())}")
        
        # Ensure values are strings and not empty
        reasoning = str(result["reasoning"]).strip()
        sketch_visual_description = str(result["sketch_visual_description"]).strip()
        
        if not reasoning or not sketch_visual_description:
            raise ValueError("Invalid response structure: empty values")
        
        sketch_desc: SketchDescription = {
            "reasoning": reasoning,
            "sketch_visual_description": sketch_visual_description,
        }
        
        logger.info("Sketch description generated successfully ✓")
        return sketch_desc
        
    except Exception as e:
        logger.exception(f"Error generating sketch description: {e}")
        # Return fallback response
        return {
            "reasoning": "Error generating visual description",
            "sketch_visual_description": "Unable to generate visual description at this time.",
        }


async def generate_sketch_image(
    *,
    sketch_visual_description: str,
    canvas_id: str,
    session_id: str,
    model: Optional[str] = None,
    aspect_ratio: str = "1:1",
) -> str:
    """
    Generate a sketch image from visual description using creative-forge's image generation system.
    
    Args:
        sketch_visual_description: Visual description text
        canvas_id: Canvas ID for the image
        session_id: Session ID for websocket updates
        model: Image generation model (default: from config)
        aspect_ratio: Image aspect ratio (default: "1:1")
        
    Returns:
        Image URL or result message
        
    Raises:
        Exception: If image generation fails
    """
    from tools.utils.image_generation_core import generate_image_with_provider
    
    # Default model selection
    if not model:
        # Try to get a default image model from config
        provider_config = config_service.app_config.get("openai", {})
        models = provider_config.get("models", {})
        image_models = [k for k, v in models.items() if v.get("type") == "image"]
        if image_models:
            model = image_models[0]
        else:
            model = "gpt-image-1"  # Fallback
    
    logger.info(f"Generating sketch image (model: {model}, aspect_ratio: {aspect_ratio})")
    
    try:
        # Map internal model names to provider-specific formats
        model_lower = model.lower() if model else ""
        original_model = model
        
        # Model name mapping for Replicate models
        replicate_model_map = {
            "replicate-nano-banana": "google/nano-banana",
            "replicate-nano-banana-pro": "google/nano-banana-pro",
            "nano-banana": "google/nano-banana",
            "nano-banana-pro": "google/nano-banana-pro",
            "nano banana": "google/nano-banana",  # Handle space-separated version
            "replicate-imagen-4": "google/imagen-4",
            "replicate-imagen-4-fast": "google/imagen-4-fast",
            "replicate-imagen-4-ultra": "google/imagen-4-ultra",
            "replicate-seedream-4": "bytedance/seedream-4",
            "replicate-dreamina-3-1": "bytedance/dreamina-3.1",
            "replicate-seededit-3": "bytedance/seededit-3.0",
            "replicate-bagel": "bytedance/bagel",
        }
        
        # Check if model needs mapping to Replicate format
        mapped_model = replicate_model_map.get(model_lower) or replicate_model_map.get(model)
        is_replicate_model = mapped_model is not None
        
        if mapped_model:
            logger.info(f"Mapping model '{model}' to Replicate format: '{mapped_model}'")
            model = mapped_model
        
        # Determine provider from model name
        # IMPORTANT: Check for Replicate models FIRST (they use owner/name format with "/")
        # Replicate models can have "google/" prefix but are still Replicate models
        if is_replicate_model or "/" in model or "replicate" in model_lower:
            # Replicate models use owner/name format (e.g., "google/nano-banana")
            provider = "replicate"
        elif "gpt" in model_lower or "openai" in model_lower or "dall-e" in model_lower:
            provider = "openai"
        elif "imagen" in model_lower or ("gemini" in model_lower and "flash" in model_lower):
            # Only route to Google provider for actual Google API models (Imagen, Gemini Flash)
            # NOT for Replicate-hosted Google models
            provider = "google"
        else:
            # Default to OpenAI for unknown models
            logger.warning(f"Unknown model '{model}', defaulting to OpenAI provider")
            provider = "openai"
        
        # Use creative-forge's unified image generation
        try:
            result = await generate_image_with_provider(
                canvas_id=canvas_id,
                session_id=session_id,
                provider=provider,
                model=model,
                prompt=sketch_visual_description,
                aspect_ratio=aspect_ratio,
            )
            
            logger.info("Sketch image generated successfully ✓")
            return result
        except Exception as provider_error:
            # If provider error occurs (e.g., invalid model), try fallback to OpenAI
            error_str = str(provider_error).lower()
            if ("invalid" in error_str and "model" in error_str) or ("unsupported" in error_str):
                logger.warning(f"Model '{model}' not supported by {provider}, falling back to OpenAI gpt-image-1")
                # Fallback to OpenAI with a supported model
                result = await generate_image_with_provider(
                    canvas_id=canvas_id,
                    session_id=session_id,
                    provider="openai",
                    model="gpt-image-1",
                    prompt=sketch_visual_description,
                    aspect_ratio=aspect_ratio,
                )
                logger.info("Sketch image generated successfully with fallback model ✓")
                return result
            else:
                # Re-raise if it's not a model validation error
                raise
        
    except Exception as e:
        logger.exception(f"Error generating sketch image: {e}")
        raise RuntimeError(f"Sketch image generation failed: {e}") from e

