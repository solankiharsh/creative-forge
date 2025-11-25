"""
Consult Persuasion Techniques Tool
Uses the book consultant knowledge base to provide expert-level persuasion techniques
based on "Hidden Persuasion: 33 Psychological Influence Techniques"
"""

from pydantic import BaseModel, Field
from typing import Optional, Annotated
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import InjectedToolCallId
from utils.book_consultant import generate_techniques
from utils.logger_config import logger


class ConsultPersuasionTechniquesInput(BaseModel):
    """Input schema for consulting persuasion techniques"""
    
    user_prompt: str = Field(
        description="The user's question or campaign brief. This will be analyzed to find relevant persuasion techniques from the knowledge base."
    )
    max_chapters: Optional[int] = Field(
        default=5,
        description="Maximum number of chapters to consult (default: 5). Higher values provide more comprehensive but slower responses."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "consult_persuasion_techniques",
    description="""
Consult expert-level persuasion techniques from "Hidden Persuasion: 33 Psychological Influence Techniques".

This tool analyzes the user's question and finds the most relevant chapters from a knowledge base of 33 proven psychological influence techniques. It then extracts and synthesizes knowledge from those chapters to provide comprehensive, actionable advice.

Use this tool when:
- User asks about persuasion techniques, marketing psychology, or influence strategies
- User wants to understand how to make campaigns more effective
- User needs expert advice on psychological triggers and techniques
- User asks "how can I persuade..." or "what techniques work for..."

The tool will:
1. Analyze the user's prompt to find relevant techniques (1-7 chapters)
2. Extract knowledge from those chapters
3. Synthesize into a comprehensive, actionable response

Examples:
- "How can I persuade traders to use my platform?" → Finds relevant techniques like Trustworthiness, Authority, Social Proof
- "What techniques work for health campaigns?" → Finds techniques like Acknowledging Resistance, Fear Appeals
- "How to create urgency in marketing?" → Finds Scarcity, Loss Aversion, Urgency techniques
""",
    args_schema=ConsultPersuasionTechniquesInput,
)
async def consult_persuasion_techniques_tool(
    user_prompt: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
    max_chapters: Optional[int] = 5,
) -> str:
    """
    Consult persuasion techniques from the book knowledge base.
    
    This tool uses the book consultant system to find and synthesize relevant
    psychological influence techniques based on the user's question.
    
    Args:
        user_prompt: User's question or campaign brief
        config: Runtime configuration (contains canvas_id, session_id)
        tool_call_id: Injected tool call identifier
        max_chapters: Maximum chapters to consult (default: 5)
        
    Returns:
        Comprehensive response with relevant persuasion techniques and applications
    """
    try:
        logger.info(f"📚 Consulting persuasion techniques for: {user_prompt[:100]}...")
        
        # Get context from config
        ctx = config.get('configurable', {})
        canvas_id = ctx.get('canvas_id', '')
        session_id = ctx.get('session_id', '')
        
        logger.info(f"📚 Canvas ID: {canvas_id}, Session ID: {session_id}")
        
        # Call the book consultant to generate techniques
        # Note: max_chapters is used to limit concurrent processing
        response = await generate_techniques(
            user_prompt=user_prompt,
            max_concurrency=max_chapters,  # Use max_chapters as concurrency limit
        )
        
        logger.info(f"✅ Persuasion techniques consultation completed ({len(response)} chars)")
        
        # Clean up any remaining corruption patterns in the response
        import re
        # Remove chapter number prefixes
        response = re.sub(r'^\d+[,\d\s]*\s*', '', response, flags=re.MULTILINE)
        # Remove "Suitability:" markers
        response = re.sub(r'Suitability:\s*(Yes|No)\s*\n*', '', response, flags=re.IGNORECASE)
        response = re.sub(r'\*\*Suitability:\*\*\s*(Yes|No)\s*\n*', '', response, flags=re.IGNORECASE)
        # Remove "Reasoning:" markers
        response = re.sub(r'Reasoning:\s*', '', response, flags=re.IGNORECASE)
        response = re.sub(r'\*\*Reasoning:\*\*\s*', '', response, flags=re.IGNORECASE)
        # Remove "Application:" markers
        response = re.sub(r'Application:\s*', '', response, flags=re.IGNORECASE)
        response = re.sub(r'\*\*Application:\*\*\s*', '', response, flags=re.IGNORECASE)
        # Clean up excessive whitespace
        response = re.sub(r'\n{3,}', '\n\n', response)
        response = re.sub(r' {3,}', ' ', response)
        response = response.strip()
        
        # Truncate very long responses to prevent agent from getting stuck processing
        # Keep first 4000 chars which should be enough for most cases (reduced from 6000)
        if len(response) > 4000:
            logger.warning(f"Response is very long ({len(response)} chars), truncating to 4000 chars to prevent processing delays")
            # Try to truncate at a sentence boundary
            truncated = response[:4000]
            last_period = truncated.rfind('.')
            if last_period > 3500:  # If we can find a sentence end near the limit
                response = truncated[:last_period + 1] + "\n\n[Note: Response truncated for length - key techniques have been provided]"
            else:
                response = truncated + "\n\n[Note: Response truncated for length - key techniques have been provided]"
        
        return response
        
    except Exception as e:
        logger.exception(f"❌ Error consulting persuasion techniques: {e}")
        return f"I encountered an error while consulting the persuasion techniques knowledge base: {str(e)}. Please try again or rephrase your question."

