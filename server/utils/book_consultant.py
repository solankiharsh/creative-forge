"""
Book Consultant Utility - Knowledge Base System for Persuasion Techniques
Adapted from content-studio for creative-forge-new

This module provides functions to:
1. Find relevant chapters from "Hidden Persuasion: 33 Psychological Influence Techniques"
2. Extract knowledge from chapters (text + images) using multimodal LLM
3. Synthesize knowledge into comprehensive responses
"""

import asyncio
import base64
import logging
import re
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any

from services.config_service import config_service
from utils.logger_config import logger

# Configure logging
log = logger

# Book content directory
BOOK_DIR = Path(__file__).parent.parent / "knowledge_base" / "persuasion_techniques"
CHAPTER_PREFIXES = tuple(f"{i:02d}_" for i in range(1, 34))

# Default configuration
DEFAULT_MAX_CONCURRENCY = 3
DEFAULT_MODEL = "gpt-4.1"  # Will be overridden by config
DEFAULT_PROVIDER = "openai"  # Will be overridden by config


def encode_image(path: Path) -> str:
    """Encode image to base64 data URI for multimodal calls"""
    try:
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return b64
    except Exception as e:
        log.error(f"Error encoding image {path}: {e}")
        raise


def media_type_from_suffix(sfx: str) -> str:
    """
    Convert file suffix to MIME media type for image files.
    
    Args:
        sfx: File suffix/extension (e.g., '.jpg', 'png', '.JPEG')
        
    Returns:
        MIME media type string for supported image formats
        
    Raises:
        ValueError: If the file extension is not supported
    """
    if not sfx:
        raise ValueError("File suffix cannot be empty")
        
    s = sfx.lower().lstrip(".")
    
    if s in ("jpg", "jpeg"):
        return "image/jpeg"
    elif s == "png":
        return "image/png"
    elif s == "gif":
        return "image/gif"
    elif s == "webp":
        return "image/webp"
    else:
        log.warning(f"Unsupported image format: {sfx}")
        raise ValueError(f"Unsupported image format: {sfx}")


async def _call_llm_with_provider(
    *,
    provider: str,
    model: str,
    messages: List[Dict[str, Any]],
    semaphore: Optional[asyncio.Semaphore] = None,
    temperature: float = 0,
) -> str:
    """
    Call LLM provider with support for multimodal messages.
    
    This function adapts content-studio's pattern to creative-forge's LangChain-based system.
    Supports OpenAI, Anthropic, and Google providers with multimodal capabilities.
    
    Args:
        provider: Provider name ("openai", "anthropic", "google")
        model: Model name
        messages: List of message dicts (supports multimodal format with images)
        semaphore: Optional semaphore for rate limiting
        temperature: Temperature setting (default: 0)
        
    Returns:
        Generated text response
        
    Raises:
        Exception: If LLM call fails
    """
    from langchain_openai import ChatOpenAI
    from langchain_anthropic import ChatAnthropic
    from langchain_google_genai import ChatGoogleGenerativeAI
    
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
            api_key=api_key,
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
        # Convert messages to LangChain format
        # LangChain expects list of dicts with "role" and "content"
        formatted_messages = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            # Handle multimodal content (list of content blocks) - for future use
            if isinstance(content, list):
                # Multimodal format (text + images)
                formatted_messages.append({
                    "role": role,
                    "content": content
                })
            else:
                # Simple text format
                formatted_messages.append({
                    "role": role,
                    "content": content
                })
        
        # Use ainvoke for async calls
        response = await llm.ainvoke(formatted_messages)
        return response.content if hasattr(response, 'content') else str(response)
    
    if semaphore:
        async with semaphore:
            return await _call()
    else:
        return await _call()


async def find_relevant_chapters(
    user_prompt: str,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    semaphore: Optional[asyncio.Semaphore] = None,
) -> str:
    """
    Find relevant chapters from the book based on user prompt.
    
    Uses LLM to analyze the prompt against chapter summaries and return
    chapter numbers in format "01,05,19" (comma-separated).
    
    Args:
        user_prompt: User's question or prompt
        provider: AI provider (default: from config)
        model: Model name (default: from config)
        semaphore: Optional semaphore for rate limiting
        
    Returns:
        Comma-separated chapter numbers (e.g., "01,05,19") or empty string if none found
    """
    # Read summaries file
    summaries_path = BOOK_DIR / "summaries.md"
    if not summaries_path.exists():
        log.error(f"summaries.md not found at {summaries_path}")
        return ""
    
    try:
        summaries_content = summaries_path.read_text(encoding="utf-8")
    except Exception as e:
        log.exception(f"Error reading summaries.md: {e}")
        return ""
    
    # Get provider and model from config if not provided
    if not provider:
        provider = DEFAULT_PROVIDER
    if not model:
        # Get default text model from config
        provider_config = config_service.app_config.get(provider, {})
        models = provider_config.get("models", {})
        text_models = [k for k, v in models.items() if v.get("type") == "text"]
        model = text_models[0] if text_models else DEFAULT_MODEL
    
    # Create relevance prompt
    allowed_chapters = [f"{i:02d}" for i in range(1, 34)]
    relevance_prompt = f"""
You are an expert in psychological influence techniques. Analyze the following user prompt and determine which chapters from the book "Hidden Persuasion: 33 Psychological Influence Techniques" would be most relevant.

User Prompt: {user_prompt}

Below is the complete summary of all 33 chapters:

{summaries_content}

Instructions:
1. Carefully read the user prompt and understand what they are trying to achieve
2. Review each chapter summary to identify which techniques would be most applicable
3. Select only the chapters that are HIGHLY relevant and would provide practical value
4. Return ONLY the chapter numbers from {allowed_chapters}
5. If no chapters are relevant, return an empty string
6. Maximum 5-7 most relevant chapters to keep the response focused

Return only the chapter numbers, nothing else.

Example output:
- 01,05,19
- 11,15
- 09
""".strip()

    messages = [
        {
            "role": "user",
            "content": relevance_prompt
        }
    ]

    MAX_RETRIES = 4
    for attempt in range(MAX_RETRIES):
        log.info(f"Attempting LLM call for chapter relevance... (Attempt {attempt + 1} of {MAX_RETRIES})")

        try:
            result = await _call_llm_with_provider(
                provider=provider,
                model=model,
                messages=messages,
                semaphore=semaphore,
                temperature=0,
            )
            log.info(f"Relevant chapters identified: {result}")

            # Extract chapter numbers using regex
            regex = r'(\d{2},)*\d{2}'
            match = re.search(regex, result)
            if match:
                log.info("Successful match found. Returning chapters.")
                return match.group()
            
            log.warning(f"No match found on attempt {attempt + 1}. Retrying...")

        except Exception as e:
            log.exception(f"Error calling LLM for chapter relevance: {e}")
            if attempt == MAX_RETRIES - 1:
                raise
            continue
    
    # If all retries failed, return empty string
    log.error("All retries exhausted for finding relevant chapters")
    return ""


async def extract_knowledge(
    knowledge_content: str,
    user_prompt: str,
    chapter_name: str,
    image_dir: Optional[Path] = None,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    semaphore: Optional[asyncio.Semaphore] = None,
) -> str:
    """
    Extract knowledge from chapter with optional images using multimodal format.
    
    Args:
        knowledge_content: Full knowledge content from chapter
        user_prompt: User's original question
        chapter_name: Name of the chapter (e.g., "01_AcknowledgeResistance")
        image_dir: Optional directory containing chapter images
        provider: AI provider (default: from config)
        model: Model name (default: from config)
        semaphore: Optional semaphore for rate limiting
        
    Returns:
        Analysis text with suitability, reasoning, and application
    """
    extraction_prompt = f"""
You are a knowledge extraction expert. Analyze the following detailed chapter content to determine if it can help answer the user's question.

Chapter: {chapter_name}
Content: {knowledge_content}

User Question: {user_prompt}

Provide a response in this format:
**Suitability:** [Yes/No]
**Reasoning:** [...]
**Application:** [...]
""".strip()

    log.info(f"Extracting images and full content from {chapter_name}")
    
    # Build messages - start with text-only for now
    # TODO: Add multimodal support later (images from chapters)
    # For now, we'll use text-only extraction which still works well
    messages = [
        {
            "role": "user",
            "content": extraction_prompt
        }
    ]
    
    # Note: Multimodal support (chapter images) can be added later
    # For OpenAI: content should be list with {"type": "text", "text": "..."} and {"type": "image_url", "image_url": {"url": "data:image/..."}}
    # For Anthropic: use separate image messages
    # For Google: use different format
    
    # Get provider and model from config if not provided
    if not provider:
        provider = DEFAULT_PROVIDER
    if not model:
        provider_config = config_service.app_config.get(provider, {})
        models = provider_config.get("models", {})
        text_models = [k for k, v in models.items() if v.get("type") == "text"]
        model = text_models[0] if text_models else DEFAULT_MODEL
    
    text = await _call_llm_with_provider(
        provider=provider,
        model=model,
        messages=messages,
        semaphore=semaphore,
        temperature=0,
    )
    log.info(f"Extract ✓ {chapter_name} ({len(text)} chars)")
    return text


async def process_chapter(
    chapter_path: Path,
    user_prompt: str,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    semaphore: Optional[asyncio.Semaphore] = None,
) -> Optional[Dict[str, str]]:
    """
    Process a single chapter: check summary relevance → if TRUE, extract knowledge.
    
    Args:
        chapter_path: Path to chapter directory
        user_prompt: User's original question
        provider: AI provider (default: from config)
        model: Model name (default: from config)
        semaphore: Optional semaphore for rate limiting
        
    Returns:
        Dictionary with chapter, analysis, and summary, or None if processing fails
    """
    chapter_name = chapter_path.name
    summary_path = chapter_path / "summary.md"
    knowledge_path = chapter_path / "knowledge.md"
    image_dir = chapter_path / "img"

    if not summary_path.exists() or not knowledge_path.exists():
        log.warning(f"Skip {chapter_name} (missing summary.md or knowledge.md)")
        return None

    try:
        summary_content = summary_path.read_text(encoding="utf-8")
    except Exception as e:
        log.exception(f"ReadErr {chapter_name} summary: {e}")
        return None

    try:
        knowledge_content = knowledge_path.read_text(encoding="utf-8")
    except Exception as e:
        log.exception(f"ReadErr {chapter_name} knowledge: {e}")
        return None

    try:
        knowledge_analysis = await extract_knowledge(
            knowledge_content,
            user_prompt,
            chapter_name,
            image_dir,
            provider=provider,
            model=model,
            semaphore=semaphore,
        )
    except Exception as e:
        log.exception(f"API Err extract {chapter_name}: {e}")
        return None

    summary_preview = summary_content[:200] + "..." if len(summary_content) > 200 else summary_content
    return {
        "chapter": chapter_name,
        "analysis": knowledge_analysis,
        "summary": summary_preview,
    }


async def compile_final_response(
    user_prompt: str,
    relevant_analyses: List[Dict[str, str]],
    provider: Optional[str] = None,
    model: Optional[str] = None,
    semaphore: Optional[asyncio.Semaphore] = None,
) -> str:
    """
    Compile all relevant chapter analyses into a final comprehensive response.
    
    Args:
        user_prompt: User's original question
        relevant_analyses: List of chapter analysis dictionaries
        provider: AI provider (default: from config)
        model: Model name (default: from config)
        semaphore: Optional semaphore for rate limiting
        
    Returns:
        Final synthesized response text
    """
    # Clean up chapter analyses - remove raw analysis markers and extract clean content
    cleaned_analyses = []
    for a in relevant_analyses:
        analysis_text = a.get('analysis', '')
        # Remove raw analysis format markers if present
        # Remove patterns like "**Suitability:** Yes" or "**Reasoning:** ..."
        analysis_text = re.sub(r'\*\*Suitability:\*\*\s*(Yes|No)\s*\n*', '', analysis_text, flags=re.IGNORECASE)
        analysis_text = re.sub(r'\*\*Reasoning:\*\*\s*', '', analysis_text, flags=re.IGNORECASE)
        analysis_text = re.sub(r'\*\*Application:\*\*\s*', '', analysis_text, flags=re.IGNORECASE)
        # Remove chapter number prefixes if they appear (e.g., "07,15,19,24,26,28")
        analysis_text = re.sub(r'^\d+[,\d\s]*\s*', '', analysis_text, flags=re.MULTILINE)
        # Remove standalone "Suitability: Yes" patterns (without markdown)
        analysis_text = re.sub(r'Suitability:\s*(Yes|No)\s*\n*', '', analysis_text, flags=re.IGNORECASE)
        analysis_text = re.sub(r'Reasoning:\s*', '', analysis_text, flags=re.IGNORECASE)
        # Remove any remaining "**" markdown markers
        analysis_text = re.sub(r'\*\*', '', analysis_text)
        # Clean up excessive whitespace and newlines
        analysis_text = re.sub(r'\n{3,}', '\n\n', analysis_text)  # Remove excessive newlines
        analysis_text = re.sub(r' {3,}', ' ', analysis_text)  # Remove excessive spaces
        analysis_text = analysis_text.strip()
        # Only keep if there's substantial content (more than 50 chars)
        if analysis_text and len(analysis_text) > 50:
            cleaned_analyses.append({
                'chapter': a.get('chapter', ''),
                'analysis': analysis_text
            })
    
    if not cleaned_analyses:
        log.warning("No cleaned analyses available after processing")
        return "I couldn't find any relevant information for your question in the available psychological influence techniques."
    
    compiled_info = "\n\n".join(
        f"**{a['chapter']}:**\n{a['analysis']}" for a in cleaned_analyses
    )

    final_prompt = f"""
You are an expert in psychological influence techniques. Based on the following relevant chapter analyses, provide a comprehensive, well-structured answer to the user's question.

User Question: {user_prompt}

Relevant Chapter Analyses:
{compiled_info}

CRITICAL FORMATTING RULES - FOLLOW THESE STRICTLY:
- Write ONLY in natural, flowing prose - NO markdown formatting markers
- DO NOT include "Suitability:", "Reasoning:", "Application:" or any similar markers
- DO NOT include chapter numbers (like "02,07,15" or "Chapter 02")
- DO NOT include "**" markdown formatting
- DO NOT repeat chapter names unnecessarily
- Write as if you're explaining to a colleague, not filling out a form

Instructions:
- Synthesize the information from all relevant chapters into a clear, coherent response
- Provide practical, actionable advice that directly addresses the user's question
- Reference specific techniques by name when applicable (e.g., "Social Proof", "Authority", "Trustworthiness")
- Structure your response with clear paragraphs, but NO markdown headings or formatting markers
- Be concise but thorough - focus on actionable insights
- Write in natural, flowing prose that synthesizes the techniques into practical guidance
- If there are contradictory chapters, prioritize the more relevant ones
- Your response should read like expert advice, not a technical report

Example of GOOD format:
"The Social Proof principle suggests showing testimonials from real users. The Authority chapter recommends displaying regulatory badges. Combine these by featuring verified user testimonials alongside Deriv's regulatory credentials."

Example of BAD format (DO NOT DO THIS):
"**Suitability:** Yes
**Reasoning:** The chapter on Social Proof...
**Application:** Use testimonials..."
""".strip()

    log.info("Synthesize → final response")
    
    messages = [
        {
            "role": "user",
            "content": final_prompt
        }
    ]
    
    # Get provider and model from config if not provided
    if not provider:
        provider = DEFAULT_PROVIDER
    if not model:
        provider_config = config_service.app_config.get(provider, {})
        models = provider_config.get("models", {})
        text_models = [k for k, v in models.items() if v.get("type") == "text"]
        model = text_models[0] if text_models else DEFAULT_MODEL
    
    text = await _call_llm_with_provider(
        provider=provider,
        model=model,
        messages=messages,
        semaphore=semaphore,
        temperature=0,
    )
    log.info(f"Synthesize ✓ ({len(text)} chars)")
    return text


async def generate_techniques(
    user_prompt: str,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    max_concurrency: int = DEFAULT_MAX_CONCURRENCY,
) -> str:
    """
    Main orchestration function: find relevant chapters → process in parallel → synthesize.
    
    This is the main entry point for the book consultant system.
    
    Args:
        user_prompt: User's question or prompt
        provider: AI provider (default: from config)
        model: Model name (default: from config)
        max_concurrency: Maximum concurrent chapter processing (default: 3)
        
    Returns:
        Comprehensive response with relevant persuasion techniques
    """
    # Create semaphore for rate limiting
    semaphore = asyncio.Semaphore(max_concurrency)
    
    # Step 1: Find relevant chapters
    relevant_chapters_str = await find_relevant_chapters(
        user_prompt,
        provider=provider,
        model=model,
        semaphore=semaphore,
    )
    
    if not relevant_chapters_str:
        log.info("No relevant chapters found")
        return "I couldn't find any relevant information for your question in the available psychological influence techniques."
    
    relevant_chapters = relevant_chapters_str.split(",")
    relevant_chapters_prefix = tuple(f"{i}_" for i in relevant_chapters)
    log.info(f"Relevant Chapters: {relevant_chapters_prefix}")

    # Step 2: Find chapter directories
    chapter_dirs = [
        d for d in BOOK_DIR.iterdir()
        if d.is_dir() and d.name.startswith(CHAPTER_PREFIXES) and d.name.startswith(relevant_chapters_prefix)
    ]
    chapter_dirs.sort()
    log.info(f"Found {len(chapter_dirs)} chapters")

    # Step 3: Process all chapters in parallel
    tasks = [
        asyncio.create_task(
            process_chapter(ch, user_prompt, provider=provider, model=model, semaphore=semaphore)
        )
        for ch in chapter_dirs
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Step 4: Filter good results
    relevant = []
    for ch, res in zip(chapter_dirs, results):
        if isinstance(res, Exception):
            log.exception(f"Unhandled {ch.name}: {res}")
            continue
        if res:
            relevant.append(res)

    if not relevant:
        log.info("No relevant chapters found after processing")
        return "I couldn't find any relevant information for your question in the available psychological influence techniques."

    # Step 5: Compile final response
    return await compile_final_response(
        user_prompt,
        relevant,
        provider=provider,
        model=model,
        semaphore=semaphore,
    )

