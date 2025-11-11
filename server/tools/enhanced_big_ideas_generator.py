"""
Enhanced Big Ideas Generator with Web Research Integration
Extends the base big_ideas_generator with PraisonAI web research capabilities
"""

from typing import Dict, Any, Optional
import logging
from tools.big_ideas_generator import big_ideas_generator_impl
from tools.web_research_tool import get_web_research_tool
from datetime import datetime

logger = logging.getLogger(__name__)


async def enhanced_big_ideas_generator_impl(
    campaign_description: str,
    target_audience: str = "traders",
    brand_tone: str = "professional",
    primary_objective: str = "drive_sales",
    num_ideas: int = 5,
    synthesis_approach: str = "3-layer",
    enable_research: bool = True,
    research_depth: str = "standard"  # "light", "standard", "deep"
) -> Dict[str, Any]:
    """
    Enhanced big ideas generator with optional web research integration
    
    Args:
        campaign_description: Campaign description or brief
        target_audience: Target audience description
        brand_tone: Brand tone (expert_authoritative, professional, casual_friendly, urgent_action)
        primary_objective: Primary objective (brand_awareness, lead_generation, drive_sales, engagement)
        num_ideas: Number of big ideas to generate
        synthesis_approach: Synthesis approach (2-layer or 3-layer)
        enable_research: Whether to enable web research (default: True)
        research_depth: Research depth - "light" (quick), "standard" (balanced), "deep" (comprehensive)
    
    Returns:
        Dict containing big ideas with optional research metadata
    """
    
    research_context = None
    research_metadata = {
        "research_enabled": enable_research,
        "research_successful": False,
        "sources_count": 0,
        "research_summary": None,
        "research_sources": []
    }
    
    # Step 1: Perform web research if enabled
    if enable_research:
        try:
            logger.info(f"🔍 Starting web research for campaign: {campaign_description[:100]}...")
            research_tool = get_web_research_tool()
            
            if not research_tool.available:
                logger.warning("Web research tool not available. Continuing without research.")
                research_metadata["research_enabled"] = False
                research_metadata["error"] = "Web research tool not available. Install PraisonAI to enable."
            else:
                # Build research queries based on campaign description and target audience
                research_queries = _build_research_queries(
                    campaign_description=campaign_description,
                    target_audience=target_audience,
                    primary_objective=primary_objective,
                    depth=research_depth
                )
                
                # Perform research for each query
                research_results = []
                all_sources = []
                
                for query in research_queries:
                    try:
                        logger.info(f"🔍 Researching: {query}")
                        result = await research_tool.search(
                            query=query,
                            max_results=5 if research_depth == "light" else (7 if research_depth == "standard" else 10),
                            include_summary=True
                        )
                        
                        if result and result.summary:
                            research_results.append({
                                "query": query,
                                "summary": result.summary,
                                "sources": result.sources,
                                "insights": result.results[:3] if result.results else []
                            })
                            all_sources.extend(result.sources)
                        
                    except Exception as e:
                        logger.warning(f"Research query failed for '{query}': {e}")
                        continue
                
                # Combine research results into context
                if research_results:
                    research_context = _format_research_context(
                        research_results=research_results,
                        campaign_description=campaign_description,
                        target_audience=target_audience
                    )
                    
                    research_metadata.update({
                        "research_successful": True,
                        "sources_count": len(set(all_sources)),
                        "research_summary": "\n\n".join([r["summary"] for r in research_results]),
                        "research_sources": list(set(all_sources))[:10],  # Limit to top 10 unique sources
                        "research_queries": research_queries,
                        "research_timestamp": datetime.now().isoformat()
                    })
                    
                    logger.info(f"✅ Research completed. Found {research_metadata['sources_count']} unique sources")
                else:
                    logger.warning("No research results found. Continuing without research context.")
                    research_metadata["error"] = "No research results found"
        
        except Exception as e:
            logger.error(f"❌ Research failed: {e}", exc_info=True)
            research_metadata["error"] = str(e)
            # Continue without research - don't fail the entire generation
    
    # Step 2: Enhance campaign description with research context
    enhanced_description = campaign_description
    if research_context:
        enhanced_description = f"""
{campaign_description}

---

CURRENT MARKET RESEARCH & INSIGHTS:
{research_context}

Please incorporate these latest market insights, trends, and competitive intelligence into the campaign ideas. 
Ensure the ideas are informed by current market conditions and leverage the research findings where relevant.
"""
        logger.info("📝 Enhanced campaign description with research context")
    
    # Step 3: Generate ideas using existing generator
    try:
        logger.info("💡 Generating big ideas...")
        result = big_ideas_generator_impl(
            campaign_description=enhanced_description,
            target_audience=target_audience,
            brand_tone=brand_tone,
            primary_objective=primary_objective,
            num_ideas=num_ideas,
            synthesis_approach=synthesis_approach
        )
        
        # Step 4: Add research metadata to result
        if result.get("success"):
            result["research_metadata"] = research_metadata
            
            # Add research indicators to ideas if research was successful
            if research_metadata.get("research_successful"):
                for idea in result.get("big_ideas", []):
                    idea["research_informed"] = True
                    idea["research_sources_count"] = research_metadata.get("sources_count", 0)
            
            logger.info(f"✅ Generated {len(result.get('big_ideas', []))} big ideas")
        else:
            # If generation failed, still return research metadata if available
            result["research_metadata"] = research_metadata
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Big ideas generation failed: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e),
            "big_ideas": [],
            "research_metadata": research_metadata
        }


def _build_research_queries(
    campaign_description: str,
    target_audience: str,
    primary_objective: str,
    depth: str = "standard"
) -> list[str]:
    """
    Build research queries based on campaign parameters
    
    Args:
        campaign_description: Campaign description
        target_audience: Target audience
        primary_objective: Primary objective
        depth: Research depth
    
    Returns:
        List of research queries
    """
    
    # Extract key terms from campaign description (simplified)
    key_terms = _extract_key_terms(campaign_description)
    
    base_queries = [
        f"current trends in {target_audience} marketing campaigns",
        f"successful {primary_objective} strategies for {target_audience}",
    ]
    
    if key_terms:
        base_queries.append(f"{' '.join(key_terms[:3])} marketing trends")
    
    # Add depth-specific queries
    if depth == "deep":
        base_queries.extend([
            f"competitor analysis {target_audience} {primary_objective}",
            f"best practices {target_audience} engagement",
            f"market insights {target_audience} advertising"
        ])
    elif depth == "standard":
        base_queries.append(f"effective {target_audience} advertising strategies")
    
    return base_queries[:5]  # Limit to 5 queries max


def _extract_key_terms(text: str, max_terms: int = 3) -> list[str]:
    """
    Extract key terms from campaign description
    
    Simple implementation - can be enhanced with NLP
    """
    # Remove common words
    stop_words = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by"}
    
    # Simple word extraction (can be enhanced)
    words = text.lower().split()
    key_words = [w for w in words if len(w) > 4 and w not in stop_words]
    
    # Return unique words, limited to max_terms
    return list(dict.fromkeys(key_words))[:max_terms]


def _format_research_context(
    research_results: list[Dict[str, Any]],
    campaign_description: str,
    target_audience: str
) -> str:
    """
    Format research results into context for campaign generation
    
    Args:
        research_results: List of research result dictionaries
        campaign_description: Original campaign description
        target_audience: Target audience
    
    Returns:
        Formatted research context string
    """
    
    context_parts = []
    
    # Add summary of all research
    context_parts.append("## Market Research Summary")
    for i, result in enumerate(research_results, 1):
        context_parts.append(f"\n### Research Area {i}: {result['query']}")
        context_parts.append(result['summary'] or "No summary available")
        
        # Add key insights if available
        if result.get('insights'):
            context_parts.append("\nKey Insights:")
            for insight in result['insights'][:2]:  # Top 2 insights per query
                if isinstance(insight, dict):
                    content = insight.get('content') or insight.get('text', '')
                    if content:
                        context_parts.append(f"- {content[:200]}...")
    
    # Add sources
    all_sources = []
    for result in research_results:
        all_sources.extend(result.get('sources', []))
    
    if all_sources:
        unique_sources = list(dict.fromkeys(all_sources))[:5]  # Top 5 unique sources
        context_parts.append(f"\n## Research Sources")
        for source in unique_sources:
            context_parts.append(f"- {source}")
    
    return "\n".join(context_parts)

