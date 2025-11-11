"""
Web Search Tool for LLM Agents
Direct tool wrapper for PraisonAI web research that agents can call
"""

from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
from langchain_core.tools import tool
import logging
from tools.web_research_tool import get_web_research_tool

logger = logging.getLogger(__name__)


class WebSearchInput(BaseModel):
    query: str = Field(description="Search query to find information on the web")
    max_results: int = Field(default=5, description="Maximum number of results to return (1-10)")
    include_summary: bool = Field(default=True, description="Whether to include a summary of results")
    domain: Optional[str] = Field(default=None, description="Optional: Search within a specific domain (e.g., 'deriv.com', 'partners.deriv.com'). If provided, search will be limited to that domain.")


@tool(
    "web_search",
    description="""
    Search the web for current information, trends, and insights using PraisonAI.
    
    This tool uses PraisonAI's web research capabilities to search the internet for:
    - Current market trends and insights
    - Competitor information and strategies
    - Industry news and reports
    - Real-time data and statistics
    - Best practices and case studies
    - Information from specific websites (e.g., deriv.com)
    
    **Domain-Specific Search:**
    - Use the 'domain' parameter to search within a specific website
    - Example: domain="deriv.com" to search only deriv.com
    - Example: domain="partners.deriv.com" to search only the partners site
    - If domain is not specified, searches the entire web
    
    The tool automatically:
    - Searches multiple sources (or specific domain if provided)
    - Extracts relevant information
    - Provides source attribution
    - Returns structured results with summaries
    
    Use this tool when you need:
    - Current market data or trends
    - Competitor analysis
    - Industry insights
    - Real-time information
    - Research-backed content
    - Information from specific websites like deriv.com
    
    Returns search results with sources and summaries.
    """,
    args_schema=WebSearchInput,
)
async def web_search_tool(
    query: str,
    max_results: int = 5,
    include_summary: bool = True,
    domain: Optional[str] = None
) -> Dict[str, Any]:
    """
    Search the web for information using PraisonAI
    
    This tool allows the LLM agent to directly search the web for current information.
    Can search the entire web or limit to a specific domain (e.g., deriv.com).
    """
    try:
        # Enhance query if domain is specified
        search_query = query
        if domain:
            # Add site-specific search to query
            domain_clean = domain.strip().lower()
            # Remove protocol if present
            if domain_clean.startswith(('http://', 'https://')):
                from urllib.parse import urlparse
                parsed = urlparse(domain_clean)
                domain_clean = parsed.netloc or parsed.path
            
            # Add site: operator to query for domain-specific search
            search_query = f"{query} site:{domain_clean}"
            logger.info(f"🔍 Web search tool called with domain-specific query: {search_query} (domain: {domain_clean})")
        else:
            logger.info(f"🔍 Web search tool called with query: {query}")
        
        research_tool = get_web_research_tool()
        
        if not research_tool.available:
            return {
                "success": False,
                "error": "Web research tool not available. PraisonAI may not be installed or configured.",
                "query": query,
                "domain": domain,
                "results": [],
                "sources": []
            }
        
        # Perform search
        result = await research_tool.search(
            query=search_query,
            max_results=min(max(max_results, 1), 10),  # Clamp between 1-10
            include_summary=include_summary
        )
        
        # Filter sources by domain if domain was specified
        filtered_sources = result.sources
        if domain:
            domain_clean = domain.strip().lower()
            if domain_clean.startswith(('http://', 'https://')):
                from urllib.parse import urlparse
                parsed = urlparse(domain_clean)
                domain_clean = parsed.netloc or parsed.path
            
            # Filter sources to only include the specified domain
            filtered_sources = [
                source for source in result.sources 
                if domain_clean in source.lower()
            ]
            logger.info(f"🔍 Filtered to {len(filtered_sources)} sources from {domain_clean}")
        
        # Format response for LLM
        response = {
            "success": True,
            "query": query,  # Original query without site: operator
            "domain": domain,
            "summary": result.summary or "No summary available",
            "sources": filtered_sources[:max_results],
            "sources_count": len(filtered_sources),
            "results_count": len(result.results),
            "search_type": "domain-specific" if domain else "general"
        }
        
        # Include key insights from results
        if result.results:
            insights = []
            for res in result.results[:3]:  # Top 3 insights
                content = res.get("content", "") or res.get("text", "")
                if content:
                    # Extract first sentence or first 200 chars
                    insight = content.split(".")[0] if "." in content else content[:200]
                    insights.append(insight)
            response["key_insights"] = insights
        
        logger.info(f"✅ Web search completed: {len(filtered_sources)} sources found (domain: {domain or 'all'})")
        return response
        
    except Exception as e:
        logger.error(f"❌ Web search tool failed: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e),
            "query": query,
            "domain": domain,
            "results": [],
            "sources": []
        }

