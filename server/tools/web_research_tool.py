"""
Web Research Tool using PraisonAI
Provides web search capabilities for content generation and research
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
import logging
from services.config_service import config_service
import os

logger = logging.getLogger(__name__)

# Try to import PraisonAI, but make it optional
try:
    from praisonaiagents import Agent
    PRAISONAI_AVAILABLE = True
except ImportError:
    try:
        from praisonai import Agent
        PRAISONAI_AVAILABLE = True
    except ImportError:
        PRAISONAI_AVAILABLE = False
        logger.warning("PraisonAI not installed. Web research features will be limited.")


class WebSearchResult(BaseModel):
    """Model for web search results"""
    query: str
    results: List[Dict[str, Any]] = Field(default_factory=list)
    sources: List[str] = Field(default_factory=list)
    summary: Optional[str] = None
    timestamp: Optional[str] = None


class WebResearchTool:
    """
    Web research tool using PraisonAI for intelligent web searches
    """
    
    def __init__(self):
        self.available = PRAISONAI_AVAILABLE
        if not self.available:
            logger.warning("PraisonAI not available. Install with: pip install praisonai")
            return
        
        # Initialize PraisonAI agent with web search tools
        # Note: PraisonAI Agent API may vary by version, so we try multiple approaches
        try:
            # Strong instructions that explicitly tell the agent to search
            instructions = """You are a web research assistant with FULL ACCESS to web search tools.
            
            CRITICAL INSTRUCTIONS:
            - You MUST use web search tools to find information. DO NOT refuse or say you can't search.
            - You have access to Tavily search, web browsing, and other search tools.
            - When asked to search, IMMEDIATELY use the available search tools.
            - Always return actual search results with sources and URLs.
            - Never say "I can't search" or "I don't have access" - you DO have access.
            - Search the web and return structured results with citations.
            
            Your job is to search the web and return factual, up-to-date information with sources."""
            
            # Try initialization with tools enabled
            # PraisonAI automatically enables tools if API keys are set (TAVILY_API_KEY, etc.)
            try:
                # Try with instructions parameter
                self.agent = Agent(instructions=instructions)
                logger.info("✅ PraisonAI agent initialized with instructions")
            except TypeError as e:
                # If that fails, try with different parameter names
                logger.warning(f"Standard initialization failed: {e}, trying alternative...")
                try:
                    self.agent = Agent(prompt=instructions)
                    logger.info("✅ PraisonAI agent initialized with prompt")
                except Exception as e2:
                    # Last resort: try with minimal parameters
                    logger.warning(f"Prompt initialization failed: {e2}, trying minimal...")
                    self.agent = Agent()
                    logger.warning("⚠️ Using minimal Agent initialization (tools may not be enabled)")
            
            # Check if Tavily is available
            tavily_key = os.getenv("TAVILY_API_KEY")
            if tavily_key:
                logger.info("✅ TAVILY_API_KEY found - web search tools should be enabled")
            else:
                logger.warning("⚠️ TAVILY_API_KEY not set - web search may be limited")
                logger.warning("   To enable full web search, set TAVILY_API_KEY in your .env file")
                logger.warning("   Get your key from: https://tavily.com")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize PraisonAI agent: {e}")
            self.available = False
    
    def _has_search_tools(self) -> bool:
        """Check if search tools are configured"""
        tavily_key = os.getenv("TAVILY_API_KEY")
        return bool(tavily_key)
    
    async def search(
        self, 
        query: str, 
        max_results: int = 5,
        include_summary: bool = True
    ) -> WebSearchResult:
        """
        Search the web for information
        
        Args:
            query: Search query
            max_results: Maximum number of results to return
            include_summary: Whether to include a summary of results
            
        Returns:
            WebSearchResult with search results and sources
        """
        if not self.available:
            return WebSearchResult(
                query=query,
                results=[],
                sources=[],
                summary="Web research not available. Please install PraisonAI."
            )
        
        try:
            # Check if query contains site: operator for domain-specific search
            is_domain_search = "site:" in query.lower()
            domain_hint = ""
            target_domain = None
            
            if is_domain_search:
                # Extract domain from site: operator
                import re
                site_match = re.search(r'site:([^\s]+)', query.lower())
                if site_match:
                    target_domain = site_match.group(1)
                    domain_hint = f"\n- IMPORTANT: Limit search results to {target_domain} only. Only return sources from {target_domain}."
            
            # Construct search prompt - be very directive
            search_prompt = f"""SEARCH THE WEB NOW for: {query}
            {domain_hint}
            
            YOU MUST:
            1. USE YOUR WEB SEARCH TOOLS IMMEDIATELY (Tavily, browsing, etc.)
            2. DO NOT refuse or say you can't search - you HAVE the tools
            3. Search the web and return actual results
            4. Find the most relevant and recent information
            5. Extract key facts and insights
            6. Cite sources with URLs
            7. Provide a concise summary
            {f"8. Only include sources from {target_domain}" if target_domain else ""}
            
            FORMAT YOUR RESPONSE AS:
            - Structured results with sources
            - Each source with title, URL, key facts
            - A concise summary at the end
            
            START SEARCHING NOW."""
            
            # Run the agent (PraisonAI Agent.run() is synchronous, not async)
            if hasattr(self.agent.run, '__call__'):
                # Check if it's async
                import inspect
                if inspect.iscoroutinefunction(self.agent.run):
                    result = await self.agent.run(search_prompt)
                else:
                    result = self.agent.run(search_prompt)
            else:
                result = self.agent.run(search_prompt)
            
            # Check if result contains refusal messages
            result_str = str(result).lower() if result else ""
            refusal_indicators = [
                "can't search",
                "cannot search",
                "don't have access",
                "no access",
                "can't perform",
                "cannot perform",
                "enable browsing",
                "grant permission"
            ]
            
            if any(indicator in result_str for indicator in refusal_indicators):
                # Agent refused to search - likely missing API key
                tavily_key = os.getenv("TAVILY_API_KEY")
                error_msg = "Web search tools are not properly configured."
                if not tavily_key:
                    error_msg += " TAVILY_API_KEY is not set. Please set it in your .env file (get key from https://tavily.com)"
                
                logger.error(f"❌ PraisonAI agent refused to search: {result_str[:200]}")
                return WebSearchResult(
                    query=query,
                    results=[],
                    sources=[],
                    summary=f"Search failed: {error_msg}. The agent returned: {str(result)[:300]}"
                )
            
            # Parse results (adjust based on PraisonAI response format)
            return self._parse_result(result, query, include_summary)
            
        except Exception as e:
            logger.error(f"Web search failed: {e}")
            return WebSearchResult(
                query=query,
                results=[],
                sources=[],
                summary=f"Search failed: {str(e)}"
            )
    
    def _parse_result(
        self, 
        result: Any, 
        query: str, 
        include_summary: bool
    ) -> WebSearchResult:
        """
        Parse PraisonAI agent result into WebSearchResult
        
        Handles various response formats from PraisonAI
        """
        from datetime import datetime
        
        # Handle string response (most common from PraisonAI)
        if isinstance(result, str):
            # Try to extract URLs from the text
            import re
            url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
            urls = re.findall(url_pattern, result)
            
            return WebSearchResult(
                query=query,
                results=[{"content": result, "type": "text"}],
                sources=list(set(urls))[:10],  # Unique URLs, max 10
                summary=result[:500] if include_summary else None,  # First 500 chars as summary
                timestamp=datetime.now().isoformat()
            )
        
        # Handle dict response
        if isinstance(result, dict):
            # Extract results
            results = result.get("results", [])
            if not results and "content" in result:
                results = [{"content": result["content"], "type": "text"}]
            
            # Extract sources
            sources = result.get("sources", [])
            if not sources and "urls" in result:
                sources = result.get("urls", [])
            
            # Extract summary
            summary = None
            if include_summary:
                summary = result.get("summary") or result.get("content")
                if summary and len(summary) > 1000:
                    summary = summary[:1000] + "..."
            
            return WebSearchResult(
                query=query,
                results=results if isinstance(results, list) else [results],
                sources=sources if isinstance(sources, list) else [sources] if sources else [],
                summary=summary,
                timestamp=datetime.now().isoformat()
            )
        
        # Handle list response
        if isinstance(result, list):
            # Assume list of result items
            sources = []
            all_content = []
            
            for item in result:
                if isinstance(item, dict):
                    if "url" in item:
                        sources.append(item["url"])
                    if "content" in item:
                        all_content.append(item["content"])
                    elif "text" in item:
                        all_content.append(item["text"])
                elif isinstance(item, str):
                    all_content.append(item)
            
            combined_content = "\n\n".join(all_content)
            
            return WebSearchResult(
                query=query,
                results=[{"content": combined_content, "type": "aggregated"}] if all_content else [],
                sources=list(set(sources))[:10],
                summary=combined_content[:500] if include_summary and combined_content else None,
                timestamp=datetime.now().isoformat()
            )
        
        # Fallback: convert to string
        return WebSearchResult(
            query=query,
            results=[{"content": str(result), "type": "unknown"}],
            sources=[],
            summary=str(result)[:500] if include_summary else None,
            timestamp=datetime.now().isoformat()
        )
    
    async def research_topic(
        self, 
        topic: str, 
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Research a topic with context
        
        Args:
            topic: Topic to research
            context: Additional context (e.g., platform, product)
            
        Returns:
            Research results with insights and sources
        """
        query = f"{topic}"
        if context:
            query += f" for {context}"
        
        result = await self.search(query, max_results=10, include_summary=True)
        
        return {
            "topic": topic,
            "context": context,
            "summary": result.summary,
            "sources": result.sources,
            "key_insights": self._extract_insights(result.results),
            "results": result.results
        }
    
    def _extract_insights(self, results: List[Dict[str, Any]]) -> List[str]:
        """Extract key insights from search results"""
        insights = []
        for result in results[:5]:  # Top 5 insights
            content = result.get("content", "") or result.get("text", "")
            if content:
                # Extract first sentence or key point
                first_sentence = content.split(".")[0] if "." in content else content[:100]
                insights.append(first_sentence)
        return insights


# Singleton instance
_web_research_tool: Optional[WebResearchTool] = None


def get_web_research_tool() -> WebResearchTool:
    """Get singleton instance of web research tool"""
    global _web_research_tool
    if _web_research_tool is None:
        _web_research_tool = WebResearchTool()
    return _web_research_tool


# Example usage function
async def search_web_example(query: str) -> Dict[str, Any]:
    """
    Example function showing how to use web research tool
    
    Usage:
        result = await search_web_example("latest trends in fintech advertising")
    """
    tool = get_web_research_tool()
    result = await tool.search(query)
    return result.dict()

