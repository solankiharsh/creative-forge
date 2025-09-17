"""
Claude Service for Trading Platform Ad Generation
Handles Claude AI integration for generating headlines, social ads, and big ideas
with trading platform compliance and emotional triggers.
Now integrated with sophisticated tools from master.py
"""

import os
import asyncio
from typing import Dict, List, Optional, Any
from anthropic import AsyncAnthropic
import re
import json
import logging

logger = logging.getLogger(__name__)

class ClaudeService:
    def __init__(self):
        self.client = None
        self.api_key = None
        self.initialized = False
        
    async def initialize(self):
        """Initialize Claude client with API key"""
        try:
            # First try environment variable
            self.api_key = os.getenv('ANTHROPIC_API_KEY')
            
            # If not found, try config service
            if not self.api_key:
                try:
                    from services.config_service import config_service
                    anthropic_config = config_service.app_config.get('anthropic', {})
                    self.api_key = anthropic_config.get('api_key', '')
                except Exception as e:
                    logger.warning(f"Could not load config service: {e}")
            
            if not self.api_key:
                logger.warning("ANTHROPIC_API_KEY not found in environment variables or config")
                return False
                
            self.client = AsyncAnthropic(api_key=self.api_key)
            self.initialized = True
            logger.info("Claude service initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Claude service: {e}")
            return False
    
    def _get_emotional_triggers_prompt(self) -> str:
        """Get emotional triggers that work for trading platforms"""
        return """
        Focus on these emotional triggers that work for trading platforms:
        
        LEARNING & GROWTH:
        - "Master the markets"
        - "Build your trading skills"
        - "Learn from the pros"
        - "Take control of your investments"
        - "Make informed decisions"
        
        ACHIEVEMENT & SUCCESS:
        - "Join successful traders"
        - "Trade like a pro"
        - "Unlock your potential"
        - "Achieve your financial goals"
        - "Build wealth through knowledge"
        
        COMMUNITY & BELONGING:
        - "Join thousands of traders"
        - "Be part of the community"
        - "Connect with like-minded traders"
        - "Learn from experienced traders"
        
        INDEPENDENCE & CONTROL:
        - "Take control of your financial future"
        - "Make your own trading decisions"
        - "Be your own boss"
        - "Trade on your terms"
        
        IMPORTANT: Avoid these prohibited phrases:
        - "Get rich quick"
        - "Guaranteed profits"
        - "Risk-free trading"
        - "Safe winning"
        - "Beat the market"
        - "Insider tips"
        - "Don't miss out"
        - "Limited time"
        """
    
    def _get_compliance_requirements(self) -> str:
        """Get compliance requirements for trading platforms"""
        return """
        COMPLIANCE REQUIREMENTS:
        
        REQUIRED DISCLAIMERS:
        - "Trading involves risk"
        - "Past performance doesn't guarantee future results"
        - "Only invest what you can afford to lose"
        - "Trade responsibly"
        
        PROHIBITED CONTENT:
        - No guarantees of profits or returns
        - No "get rich quick" messaging
        - No risk-free trading claims
        - No insider information suggestions
        - No emotional manipulation ("don't miss out")
        - No time pressure tactics
        
        COMPLIANCE-SAFE MESSAGING:
        - Focus on education and learning
        - Emphasize skill development
        - Highlight risk management
        - Promote responsible trading
        - Encourage informed decision-making
        """
    
    def _get_visual_preferences(self) -> str:
        """Get visual preferences for trading platform ads"""
        return """
        VISUAL PREFERENCES FOR TRADING PLATFORMS:
        
        "UGLY BUT EFFECTIVE" VISUALS:
        - Charts and graphs (candlestick charts, line graphs)
        - Educational diagrams (trading concepts, risk management)
        - Data visualizations (market analysis, performance metrics)
        - Simple, clean layouts with focus on content
        - Professional color schemes (blues, grays, whites)
        
        AVOID:
        - Flashy, overly designed graphics
        - Stock photos of people celebrating money
        - Overly polished, "salesy" imagery
        - Bright, attention-grabbing colors
        - Complex animations or effects
        
        FOCUS ON:
        - Educational content presentation
        - Data-driven visuals
        - Professional, trustworthy appearance
        - Clean, readable layouts
        - Content that builds credibility
        """
    
    def _get_best_performing_examples(self) -> str:
        """Get examples of best performing trading platform ads"""
        return """
        BEST PERFORMING TRADING PLATFORM AD EXAMPLES:
        
        EDUCATIONAL FOCUS:
        "Learn to Trade Like a Pro - Free Course"
        "Master Technical Analysis in 30 Days"
        "Build Your Trading Skills with Expert Guidance"
        
        COMMUNITY & SUPPORT:
        "Join 50,000+ Traders Learning Together"
        "Get Support from Experienced Traders"
        "Learn from Real Trading Success Stories"
        
        TOOLS & FEATURES:
        "Advanced Charting Tools for Better Analysis"
        "Risk Management Tools Every Trader Needs"
        "Real-time Market Data and Analysis"
        
        RESPONSIBLE TRADING:
        "Trade Responsibly with Proper Risk Management"
        "Learn Risk Management Before You Start Trading"
        "Build a Sustainable Trading Strategy"
        
        These examples work because they:
        - Focus on education and skill development
        - Emphasize community and support
        - Highlight tools and features
        - Promote responsible trading practices
        - Avoid prohibited "get rich quick" messaging
        """
    
    async def generate_headlines(self, campaign_description: str, context: Optional[Dict] = None) -> List[str]:
        """Generate 10 headlines for trading platform campaigns using advanced Tree of Thoughts methodology"""
        if not self.initialized:
            await self.initialize()

        if not self.client:
            raise Exception("Claude service not initialized")

        try:
            # Use our sophisticated advanced headline generator
            from tools.advanced_headline_generator import advanced_headline_generator_func

            # Extract parameters from context
            primary_objective = context.get("primary_objective", "lead_generation") if context else "lead_generation"
            brand_tone = context.get("brand_tone", "professional") if context else "professional"
            use_tot = context.get("use_tree_of_thoughts", True) if context else True

            logger.info(f"Using advanced headline generator with objective: {primary_objective}, tone: {brand_tone}, ToT: {use_tot}")

            # Call the advanced headline generator tool
            result = advanced_headline_generator_func(
                campaign_description=campaign_description,
                primary_objective=primary_objective,
                brand_tone=brand_tone,
                use_tree_of_thoughts=use_tot
            )

            if result.get("success", False) and result.get("headlines"):
                headlines = []
                for headline_item in result["headlines"]:
                    if isinstance(headline_item, dict):
                        headlines.append(headline_item.get("text", str(headline_item)))
                    else:
                        headlines.append(str(headline_item))

                logger.info(f"Advanced generator produced {len(headlines)} headlines")
                return headlines[:10]  # Ensure max 10
            else:
                logger.warning(f"Advanced generator failed: {result.get('error', 'Unknown error')}")
                # Fall back to original method
                return await self._generate_headlines_fallback(campaign_description, context)

        except Exception as e:
            logger.error(f"Error with advanced headline generator: {e}")
            # Fall back to original method
            return await self._generate_headlines_fallback(campaign_description, context)

    async def _generate_headlines_fallback(self, campaign_description: str, context: Optional[Dict] = None) -> List[str]:
        """Fallback headline generation using original Claude method"""
        
        system_prompt = f"""
        You are an expert copywriter specializing in trading platform marketing.
        Generate 10 compelling headlines for trading platform campaigns.
        
        {self._get_emotional_triggers_prompt()}
        
        {self._get_compliance_requirements()}
        
        {self._get_visual_preferences()}
        
        {self._get_best_performing_examples()}
        
        IMPORTANT RULES:
        1. Each headline must be compliant with trading platform regulations
        2. Focus on education, skill development, and responsible trading
        3. Use emotional triggers that emphasize learning and growth
        4. Avoid any "get rich quick" or guarantee language
        5. Make headlines compelling but honest
        6. Keep headlines between 5-12 words
        7. Return ONLY a JSON array of 10 strings, no other text
        """
        
        user_prompt = f"""
        Campaign Description: {campaign_description}
        
        Context: {json.dumps(context) if context else "None"}
        
        Generate 10 unique, compliant headlines for this trading platform campaign.
        """
        
        try:
            response = await self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1000,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}]
            )
            
            content = response.content[0].text
            
            # Try to parse as JSON first
            try:
                headlines = json.loads(content)
                if isinstance(headlines, list) and len(headlines) > 0:
                    # Ensure we have strings and take up to 10
                    headlines = [str(h).strip() for h in headlines[:10]]
                    return headlines
            except json.JSONDecodeError:
                pass
            
            # If JSON parsing fails, try to extract headlines from text
            # Look for numbered lists or bullet points
            lines = content.split('\n')
            headlines = []
            
            for line in lines:
                line = line.strip()
                # Skip empty lines
                if not line:
                    continue
                # Remove numbering (1., 2., etc.) or bullets (-, *, etc.)
                line = re.sub(r'^[\d\.\-\*\•\s]+', '', line).strip()
                # Remove quotes if present
                # line = line.strip('"'')
                # Skip if it looks like a header or instruction
                if line and not any(word in line.lower() for word in ['headline', 'campaign', 'generate', 'return', 'json']):
                    headlines.append(line)
                    if len(headlines) >= 10:
                        break
            
            # If we still don't have headlines, create some fallback ones
            if not headlines:
                headlines = [
                    f"Learn Trading Skills for {campaign_description[:30]}...",
                    f"Master Trading with Expert Guidance",
                    f"Build Your Trading Knowledge Today",
                    f"Join Our Trading Community",
                    f"Start Your Trading Journey Right"
                ]
            
            return headlines[:10]
            
        except Exception as e:
            logger.error(f"Error generating headlines: {e}")
            raise
    
    async def generate_social_ads(self, campaign_description: str, headlines: List[str], context: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """Generate 10 social media ads with visual concepts using sophisticated methodology"""
        if not self.initialized:
            await self.initialize()

        if not self.client:
            raise Exception("Claude service not initialized")

        try:
            # Use our sophisticated visual ad generator
            from tools.visual_ad_generator import complete_social_ad_generator_func

            # Extract parameters from context
            target_audience = context.get("target_audience", "traders") if context else "traders"
            brand_tone = context.get("brand_tone", "professional") if context else "professional"
            num_ads = min(context.get("num_ads", 10) if context else 10, 10)  # Max 10

            logger.info(f"Using complete social ad generator with {len(headlines)} headlines, audience: {target_audience}")

            # Call the complete social ad generator
            result = complete_social_ad_generator_func(
                campaign_description=campaign_description,
                headlines=headlines if headlines else None,
                target_audience=target_audience,
                brand_tone=brand_tone,
                num_ads=num_ads
            )

            if result.get("success", False) and result.get("social_ads"):
                social_ads = result["social_ads"]

                # Convert to expected format for the existing API
                formatted_ads = []
                for ad in social_ads:
                    formatted_ad = {
                        "headline": ad.get("headline", "Learn to Trade"),
                        "description": ad.get("copy", "Discover professional trading education"),
                        "cta": ad.get("cta", "Get Started"),
                        "target_audience": ad.get("target_audience", target_audience),
                        "emotional_trigger": "Learning and Growth",
                        "visual_description": ad.get("visual_concept", {}).get("visual", "Professional trading environment"),
                        "visual_method": ad.get("visual_method", "Metaphorical"),
                        "compliance_score": ad.get("compliance_score", 85),
                        "compliance_level": ad.get("compliance_level", "green")
                    }
                    formatted_ads.append(formatted_ad)

                logger.info(f"Complete social ad generator produced {len(formatted_ads)} ads")
                return formatted_ads[:10]  # Ensure max 10
            else:
                logger.warning(f"Complete social ad generator failed: {result.get('error', 'Unknown error')}")
                return await self._generate_social_ads_fallback(campaign_description, headlines, context)

        except Exception as e:
            logger.error(f"Error with complete social ad generator: {e}")
            return await self._generate_social_ads_fallback(campaign_description, headlines, context)

    async def _generate_social_ads_fallback(self, campaign_description: str, headlines: List[str], context: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """Fallback social ads generation using original Claude method"""
        
        system_prompt = f"""
        You are an expert social media copywriter for trading platforms.
        Create 10 social media ads using the provided headlines.
        
        {self._get_emotional_triggers_prompt()}
        
        {self._get_compliance_requirements()}
        
        {self._get_visual_preferences()}
        
        {self._get_best_performing_examples()}
        
        AD FORMAT REQUIREMENTS:
        - Each ad should be 1-3 sentences
        - Include a clear call-to-action
        - Focus on education and skill development
        - Emphasize community and support
        - Highlight platform features and tools
        - Maintain compliance with trading regulations
        
        CRITICAL: Return ONLY a valid JSON array with exactly 10 objects. Each object must have these exact fields:
        - "headline": The main headline (string)
        - "description": The ad description (string, 1-3 sentences)
        - "cta": Call-to-action text (string)
        - "target_audience": Who this ad targets (string)
        - "emotional_trigger": The main emotional trigger used (string)
        
        Do not include any text before or after the JSON array. Start with [ and end with ].
        """
        
        user_prompt = f"""
        Campaign Description: {campaign_description}
        
        Headlines to use: {json.dumps(headlines)}
        
        Context: {json.dumps(context) if context else "None"}
        
        Generate 10 social media ads using the provided headlines, focusing on education and responsible trading.
        Return ONLY the JSON array, no other text.
        """
        
        try:
            response = await self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2000,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}]
            )
            
            content = response.content[0].text.strip()
            logger.info(f"Raw Claude response for social ads: {content[:500]}...")
            
            # Try to clean the response if it has extra text
            if content.startswith('```json'):
                content = content[7:]
            if content.endswith('```'):
                content = content[:-3]
            if content.startswith('```'):
                content = content[3:]
            
            content = content.strip()
            
            # Find the JSON array in the response
            start_idx = content.find('[')
            end_idx = content.rfind(']')
            
            if start_idx != -1 and end_idx != -1:
                content = content[start_idx:end_idx + 1]
            
            ads = json.loads(content)
            
            if not isinstance(ads, list):
                raise ValueError(f"Expected list, got {type(ads)}")
            
            if len(ads) != 10:
                logger.warning(f"Expected 10 ads, got {len(ads)}")
                # Pad with empty objects if needed
                while len(ads) < 10:
                    ads.append({
                        "headline": "Learn to Trade Responsibly",
                        "description": "Build your trading skills with our educational platform.",
                        "cta": "Start Learning Today",
                        "target_audience": "Beginners",
                        "emotional_trigger": "Learning and Growth"
                    })
                # Truncate if too many
                ads = ads[:10]
            
            # Validate each ad has required fields
            for i, ad in enumerate(ads):
                if not isinstance(ad, dict):
                    ads[i] = {
                        "headline": "Learn to Trade Responsibly",
                        "description": "Build your trading skills with our educational platform.",
                        "cta": "Start Learning Today",
                        "target_audience": "Beginners",
                        "emotional_trigger": "Learning and Growth"
                    }
                else:
                    # Ensure all required fields exist
                    required_fields = ["headline", "description", "cta", "target_audience", "emotional_trigger"]
                    for field in required_fields:
                        if field not in ad or not isinstance(ad[field], str):
                            ad[field] = f"Default {field.replace('_', ' ').title()}"
            
            return ads
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}")
            logger.error(f"Raw content: {content}")
            # Return fallback ads
            return [
                {
                    "headline": "Learn to Trade Responsibly",
                    "description": "Build your trading skills with our educational platform. Join thousands of traders learning together.",
                    "cta": "Start Learning Today",
                    "target_audience": "Beginners",
                    "emotional_trigger": "Learning and Growth"
                }
            ] * 10
        except Exception as e:
            logger.error(f"Error generating social ads: {e}")
            logger.error(f"Raw content that failed: {content[:1000] if "content" in locals() else "No content"}")
            logger.error(f"Raw content: {content}")
            raise
    
    async def generate_big_ideas(self, campaign_description: str, context: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """Generate big ideas in Apple 'Think Different' or Nike style using sophisticated frameworks"""
        if not self.initialized:
            await self.initialize()

        if not self.client:
            raise Exception("Claude service not initialized")

        try:
            # Use our sophisticated big ideas generator
            from tools.big_ideas_generator import big_ideas_generator_func

            # Extract parameters from context
            target_audience = context.get("target_audience", "traders") if context else "traders"
            brand_tone = context.get("brand_tone", "professional") if context else "professional"
            primary_objective = context.get("primary_objective", "drive_sales") if context else "drive_sales"
            synthesis_approach = context.get("synthesis_approach", "3-layer") if context else "3-layer"
            num_ideas = min(context.get("num_ideas", 5) if context else 5, 5)  # Max 5

            logger.info(f"Using big ideas generator with audience: {target_audience}, objective: {primary_objective}, synthesis: {synthesis_approach}")

            # Call the big ideas generator
            result = big_ideas_generator_func(
                campaign_description=campaign_description,
                target_audience=target_audience,
                brand_tone=brand_tone,
                primary_objective=primary_objective,
                num_ideas=num_ideas,
                synthesis_approach=synthesis_approach
            )

            if result.get("success", False) and result.get("big_ideas"):
                big_ideas = result["big_ideas"]

                # Convert to expected format for the existing API
                formatted_ideas = []
                for idea in big_ideas:
                    formatted_idea = {
                        "concept": idea.get("concept", "Trade with Confidence"),
                        "tagline": idea.get("taglines", ["Trade Smart"])[0] if idea.get("taglines") else "Trade Smart",
                        "description": idea.get("message", "Empower your trading journey"),
                        "target_emotion": idea.get("emotional_impact", "Empowerment"),
                        "visual_style": idea.get("visual_concept", "Professional, clean design"),
                        "framework": idea.get("framework", "empowerment"),
                        "compliance_notes": idea.get("compliance_notes", "Educational focus")
                    }
                    formatted_ideas.append(formatted_idea)

                logger.info(f"Big ideas generator produced {len(formatted_ideas)} ideas")
                return formatted_ideas[:5]  # Ensure max 5
            else:
                logger.warning(f"Big ideas generator failed: {result.get('error', 'Unknown error')}")
                return await self._generate_big_ideas_fallback(campaign_description, context)

        except Exception as e:
            logger.error(f"Error with big ideas generator: {e}")
            return await self._generate_big_ideas_fallback(campaign_description, context)

    async def _generate_big_ideas_fallback(self, campaign_description: str, context: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """Fallback big ideas generation using original Claude method"""
        
        system_prompt = f"""
        You are a creative director specializing in inspirational trading platform campaigns.
        Create 5 big, inspirational ideas in the style of Apple's "Think Different" or Nike's "Just Do It".
        
        {self._get_emotional_triggers_prompt()}
        
        {self._get_compliance_requirements()}
        
        {self._get_visual_preferences()}
        
        {self._get_best_performing_examples()}
        
        BIG IDEA REQUIREMENTS:
        - Each idea should be inspirational and aspirational
        - Focus on empowerment, learning, and growth
        - Emphasize taking control of your financial future
        - Highlight the journey of becoming a skilled trader
        - Avoid any "get rich quick" messaging
        - Make ideas that resonate with both beginners and experienced traders
        - Keep the tone professional but inspiring
        
        CRITICAL: Return ONLY a valid JSON array with exactly 5 objects. Each object must have these exact fields:
        - "concept": The big idea concept (string, 1-2 sentences)
        - "tagline": A memorable tagline (string)
        - "description": Detailed description of the idea (string)
        - "target_emotion": The primary emotion this idea evokes (string)
        - "visual_style": Description of the visual approach (string)
        
        Do not include any text before or after the JSON array. Start with [ and end with ].
        """
        
        user_prompt = f"""
        Campaign Description: {campaign_description}
        
        Context: {json.dumps(context) if context else "None"}
        
        Generate 5 big, inspirational ideas for a trading platform that are compliant and focus on education.
        Return ONLY the JSON array, no other text.
        """
        
        try:
            response = await self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1500,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}]
            )
            
            content = response.content[0].text.strip()
            logger.info(f"Raw Claude response for big ideas: {content[:500]}...")
            
            # Try to clean the response if it has extra text
            if content.startswith('```json'):
                content = content[7:]
            if content.endswith('```'):
                content = content[:-3]
            if content.startswith('```'):
                content = content[3:]
            
            content = content.strip()
            
            # Find the JSON array in the response
            start_idx = content.find('[')
            end_idx = content.rfind(']')
            
            if start_idx != -1 and end_idx != -1:
                content = content[start_idx:end_idx + 1]
            
            big_ideas = json.loads(content)
            
            if not isinstance(big_ideas, list):
                raise ValueError(f"Expected list, got {type(big_ideas)}")
            
            if len(big_ideas) != 5:
                logger.warning(f"Expected 5 big ideas, got {len(big_ideas)}")
                # Pad with empty objects if needed
                while len(big_ideas) < 5:
                    big_ideas.append({
                        "concept": "Empower traders to take control of their financial future through education",
                        "tagline": "Trade with Confidence",
                        "description": "A comprehensive platform that teaches responsible trading practices and builds lasting skills.",
                        "target_emotion": "Empowerment",
                        "visual_style": "Clean, professional design with educational focus"
                    })
                # Truncate if too many
                big_ideas = big_ideas[:5]
            
            # Validate each idea has required fields
            for i, idea in enumerate(big_ideas):
                if not isinstance(idea, dict):
                    big_ideas[i] = {
                        "concept": "Empower traders to take control of their financial future through education",
                        "tagline": "Trade with Confidence",
                        "description": "A comprehensive platform that teaches responsible trading practices and builds lasting skills.",
                        "target_emotion": "Empowerment",
                        "visual_style": "Clean, professional design with educational focus"
                    }
                else:
                    # Ensure all required fields exist
                    required_fields = ["concept", "tagline", "description", "target_emotion", "visual_style"]
                    for field in required_fields:
                        if field not in idea or not isinstance(idea[field], str):
                            idea[field] = f"Default {field.replace('_', ' ').title()}"
            
            return big_ideas
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}")
            logger.error(f"Raw content: {content}")
            # Return fallback ideas
            return [
                {
                    "concept": "Empower traders to take control of their financial future through education",
                    "tagline": "Trade with Confidence",
                    "description": "A comprehensive platform that teaches responsible trading practices and builds lasting skills.",
                    "target_emotion": "Empowerment",
                    "visual_style": "Clean, professional design with educational focus"
                }
            ] * 5
        except Exception as e:
            logger.error(f"Error generating big ideas: {e}")
            logger.error(f"Raw content: {content}")
            raise

# Global instance
claude_service = ClaudeService()
