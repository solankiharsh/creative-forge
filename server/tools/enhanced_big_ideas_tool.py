"""
Enhanced Big Ideas Generator Tool with Web Research
Tool wrapper for LangChain/LangGraph integration
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from langchain_core.tools import tool
import logging
from tools.enhanced_big_ideas_generator import enhanced_big_ideas_generator_impl

logger = logging.getLogger(__name__)


class EnhancedBigIdeasInput(BaseModel):
    campaign_description: str = Field(description="Campaign description or brief")
    target_audience: str = Field(default="traders", description="Target audience description")
    brand_tone: str = Field(default="professional", description="Brand tone: expert_authoritative, professional, casual_friendly, or urgent_action")
    primary_objective: str = Field(default="drive_sales", description="Primary objective: brand_awareness, lead_generation, drive_sales, or engagement")
    num_ideas: int = Field(default=5, description="Number of big ideas to generate (max 10)")
    synthesis_approach: str = Field(default="3-layer", description="Synthesis approach: 2-layer or 3-layer")
    enable_research: bool = Field(default=True, description="Enable web research using PraisonAI for market insights")
    research_depth: str = Field(default="standard", description="Research depth: light, standard, or deep")


@tool(
    "enhanced_big_ideas_generator",
    description="""
    Generate Apple/Nike style big campaign ideas with optional web research.
    
    This tool uses PraisonAI web research to gather current market insights, trends, and competitive intelligence
    before generating campaign ideas. The research ensures ideas are informed by the latest market data.
    
    When enable_research is True:
    - Conducts web research on current trends, competitor strategies, and market insights
    - Incorporates research findings into campaign ideas
    - Provides source attribution for transparency
    
    Research depth options:
    - "light": Quick research (3-5 sources, ~20 seconds)
    - "standard": Balanced research (5-7 sources, ~30 seconds) 
    - "deep": Comprehensive research (7-10 sources, ~40 seconds)
    
    Returns big ideas with research metadata including sources and insights.
    """,
    args_schema=EnhancedBigIdeasInput,
)
async def enhanced_big_ideas_tool(
    campaign_description: str,
    target_audience: str = "traders",
    brand_tone: str = "professional",
    primary_objective: str = "drive_sales",
    num_ideas: int = 5,
    synthesis_approach: str = "3-layer",
    enable_research: bool = True,
    research_depth: str = "standard"
) -> Dict[str, Any]:
    """
    Generate big ideas with optional web research
    
    This tool explicitly uses PraisonAI web research when enable_research is True.
    """
    try:
        logger.info(f"🔍 Enhanced Big Ideas Tool called with research={enable_research}, depth={research_depth}")
        
        result = await enhanced_big_ideas_generator_impl(
            campaign_description=campaign_description,
            target_audience=target_audience,
            brand_tone=brand_tone,
            primary_objective=primary_objective,
            num_ideas=min(num_ideas, 10),  # Cap at 10
            synthesis_approach=synthesis_approach,
            enable_research=enable_research,
            research_depth=research_depth
        )
        
        # Format result for tool response
        if result.get("success"):
            ideas = result.get("big_ideas", [])
            research_meta = result.get("research_metadata", {})
            
            response = {
                "success": True,
                "big_ideas": ideas,
                "total_ideas": len(ideas),
                "research_enabled": research_meta.get("research_enabled", False),
                "research_successful": research_meta.get("research_successful", False),
                "sources_count": research_meta.get("sources_count", 0),
            }
            
            # Include research summary if available
            if research_meta.get("research_summary"):
                response["research_summary"] = research_meta.get("research_summary")
            
            # Include sources if available
            if research_meta.get("research_sources"):
                response["research_sources"] = research_meta.get("research_sources")[:5]  # Top 5 sources
            
            logger.info(f"✅ Generated {len(ideas)} big ideas with research={research_meta.get('research_enabled', False)}")
            return response
        else:
            return {
                "success": False,
                "error": result.get("error", "Unknown error"),
                "big_ideas": []
            }
            
    except Exception as e:
        logger.error(f"❌ Enhanced big ideas tool failed: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e),
            "big_ideas": []
        }

