"""
Call-to-Action Optimization Service
Optimizes call-to-action buttons and text for better conversion rates.
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class CTAType(Enum):
    LEARN_MORE = "learn_more"
    SIGN_UP = "sign_up"
    GET_STARTED = "get_started"
    DOWNLOAD = "download"
    CONTACT = "contact"
    SHOP_NOW = "shop_now"
    SUBSCRIBE = "subscribe"
    FOLLOW = "follow"
    CONNECT = "connect"
    DISCOVER = "discover"

class CTAStyle(Enum):
    URGENT = "urgent"
    FRIENDLY = "friendly"
    PROFESSIONAL = "professional"
    PLAYFUL = "playful"
    AUTHORITATIVE = "authoritative"
    INTRIGUING = "intriguing"

@dataclass
class OptimizedCTA:
    cta_type: CTAType
    text: str
    style: CTAStyle
    urgency_level: str
    conversion_score: float
    alternatives: List[str]
    best_practices: List[str]
    platform_optimized: bool

class CTAOptimizationService:
    def __init__(self):
        self.cta_templates = {
            CTAType.LEARN_MORE: {
                "texts": [
                    "Learn More",
                    "Discover How",
                    "Find Out More",
                    "Explore Now",
                    "See How It Works"
                ],
                "style": CTAStyle.FRIENDLY,
                "conversion_score": 0.7
            },
            CTAType.SIGN_UP: {
                "texts": [
                    "Sign Up Free",
                    "Get Started Free",
                    "Join Now",
                    "Create Account",
                    "Start Your Journey"
                ],
                "style": CTAStyle.URGENT,
                "conversion_score": 0.8
            },
            CTAType.GET_STARTED: {
                "texts": [
                    "Get Started",
                    "Start Trading",
                    "Begin Now",
                    "Launch Your Account",
                    "Start Today"
                ],
                "style": CTAStyle.PROFESSIONAL,
                "conversion_score": 0.85
            },
            CTAType.DOWNLOAD: {
                "texts": [
                    "Download Now",
                    "Get the App",
                    "Install Free",
                    "Download Free",
                    "Get Started"
                ],
                "style": CTAStyle.URGENT,
                "conversion_score": 0.75
            },
            CTAType.CONTACT: {
                "texts": [
                    "Contact Us",
                    "Get in Touch",
                    "Speak to an Expert",
                    "Talk to Us",
                    "Connect with Us"
                ],
                "style": CTAStyle.PROFESSIONAL,
                "conversion_score": 0.6
            },
            CTAType.SHOP_NOW: {
                "texts": [
                    "Shop Now",
                    "Buy Now",
                    "Purchase",
                    "Order Now",
                    "Get Yours"
                ],
                "style": CTAStyle.URGENT,
                "conversion_score": 0.9
            },
            CTAType.SUBSCRIBE: {
                "texts": [
                    "Subscribe",
                    "Follow Us",
                    "Stay Updated",
                    "Join Our List",
                    "Get Updates"
                ],
                "style": CTAStyle.FRIENDLY,
                "conversion_score": 0.65
            },
            CTAType.FOLLOW: {
                "texts": [
                    "Follow",
                    "Follow Us",
                    "Join Us",
                    "Connect",
                    "Stay Connected"
                ],
                "style": CTAStyle.FRIENDLY,
                "conversion_score": 0.6
            },
            CTAType.CONNECT: {
                "texts": [
                    "Connect",
                    "Network",
                    "Join Our Community",
                    "Meet Traders",
                    "Connect Now"
                ],
                "style": CTAStyle.PROFESSIONAL,
                "conversion_score": 0.7
            },
            CTAType.DISCOVER: {
                "texts": [
                    "Discover",
                    "Explore",
                    "Find Out",
                    "Uncover",
                    "Reveal"
                ],
                "style": CTAStyle.INTRIGUING,
                "conversion_score": 0.75
            }
        }
        
        self.style_modifiers = {
            CTAStyle.URGENT: {
                "urgency_words": ["Now", "Today", "Immediately", "Limited Time", "Act Fast"],
                "punctuation": "!",
                "color": "Red/Orange",
                "tone": "Action-oriented, time-sensitive"
            },
            CTAStyle.FRIENDLY: {
                "urgency_words": ["Free", "Easy", "Simple", "Quick", "Welcome"],
                "punctuation": "",
                "color": "Blue/Green",
                "tone": "Approachable, welcoming"
            },
            CTAStyle.PROFESSIONAL: {
                "urgency_words": ["Professional", "Expert", "Advanced", "Premium", "Quality"],
                "punctuation": "",
                "color": "Blue/Navy",
                "tone": "Trustworthy, authoritative"
            },
            CTAStyle.PLAYFUL: {
                "urgency_words": ["Fun", "Exciting", "Amazing", "Awesome", "Cool"],
                "punctuation": "!",
                "color": "Bright colors",
                "tone": "Energetic, fun"
            },
            CTAStyle.AUTHORITATIVE: {
                "urgency_words": ["Proven", "Guaranteed", "Certified", "Official", "Trusted"],
                "punctuation": "",
                "color": "Dark colors",
                "tone": "Confident, reliable"
            },
            CTAStyle.INTRIGUING: {
                "urgency_words": ["Secret", "Hidden", "Exclusive", "Insider", "Behind"],
                "punctuation": "?",
                "color": "Purple/Mysterious",
                "tone": "Curious, mysterious"
            }
        }
        
        self.best_practices = {
            "general": [
                "Use action verbs",
                "Keep it concise (2-4 words)",
                "Create urgency without pressure",
                "Be specific about the benefit",
                "Use first person when appropriate"
            ],
            "trading_platform": [
                "Emphasize education and learning",
                "Avoid financial promises",
                "Focus on skill development",
                "Include risk disclaimers",
                "Use professional language"
            ],
            "compliance": [
                "Avoid 'guaranteed' language",
                "Don't promise profits",
                "Focus on education",
                "Include appropriate disclaimers",
                "Use responsible language"
            ]
        }

    def optimize_cta(self, original_cta: str, ad_content: Dict[str, Any], 
                    target_audience: str = "general", platform: str = "facebook") -> OptimizedCTA:
        """Optimize call-to-action based on content and context"""
        
        # Determine CTA type from original text
        cta_type = self._determine_cta_type(original_cta)
        
        # Determine appropriate style
        style = self._determine_cta_style(ad_content, target_audience, platform)
        
        # Generate optimized text
        optimized_text = self._generate_optimized_text(cta_type, style, ad_content, target_audience)
        
        # Calculate conversion score
        conversion_score = self._calculate_conversion_score(optimized_text, style, cta_type)
        
        # Generate alternatives
        alternatives = self._generate_alternatives(cta_type, style)
        
        # Get best practices
        best_practices = self._get_best_practices(cta_type, style)
        
        # Check platform optimization
        platform_optimized = self._is_platform_optimized(optimized_text, platform)
        
        # Determine urgency level
        urgency_level = self._determine_urgency_level(style, optimized_text)
        
        return OptimizedCTA(
            cta_type=cta_type,
            text=optimized_text,
            style=style,
            urgency_level=urgency_level,
            conversion_score=conversion_score,
            alternatives=alternatives,
            best_practices=best_practices,
            platform_optimized=platform_optimized
        )

    def _determine_cta_type(self, cta_text: str) -> CTAType:
        """Determine CTA type from text"""
        cta_lower = cta_text.lower()
        
        if any(word in cta_lower for word in ["learn", "discover", "find out", "explore"]):
            return CTAType.LEARN_MORE
        elif any(word in cta_lower for word in ["sign up", "register", "join", "create account"]):
            return CTAType.SIGN_UP
        elif any(word in cta_lower for word in ["get started", "start", "begin", "launch"]):
            return CTAType.GET_STARTED
        elif any(word in cta_lower for word in ["download", "install", "get app"]):
            return CTAType.DOWNLOAD
        elif any(word in cta_lower for word in ["contact", "get in touch", "speak", "talk"]):
            return CTAType.CONTACT
        elif any(word in cta_lower for word in ["shop", "buy", "purchase", "order"]):
            return CTAType.SHOP_NOW
        elif any(word in cta_lower for word in ["subscribe", "follow", "stay updated"]):
            return CTAType.SUBSCRIBE
        elif any(word in cta_lower for word in ["connect", "network", "meet"]):
            return CTAType.CONNECT
        else:
            return CTAType.LEARN_MORE

    def _determine_cta_style(self, ad_content: Dict[str, Any], target_audience: str, platform: str) -> CTAStyle:
        """Determine appropriate CTA style"""
        content_text = f"{ad_content.get('headline', '')} {ad_content.get('description', '')}".lower()
        
        # Audience-based style selection
        if "beginner" in target_audience.lower():
            return CTAStyle.FRIENDLY
        elif "professional" in target_audience.lower():
            return CTAStyle.PROFESSIONAL
        elif "expert" in target_audience.lower():
            return CTAStyle.AUTHORITATIVE
        
        # Content-based style selection
        if any(word in content_text for word in ["urgent", "limited", "act now", "don't miss"]):
            return CTAStyle.URGENT
        elif any(word in content_text for word in ["learn", "education", "course", "training"]):
            return CTAStyle.FRIENDLY
        elif any(word in content_text for word in ["professional", "expert", "advanced"]):
            return CTAStyle.PROFESSIONAL
        elif any(word in content_text for word in ["secret", "exclusive", "insider"]):
            return CTAStyle.INTRIGUING
        else:
            return CTAStyle.FRIENDLY

    def _generate_optimized_text(self, cta_type: CTAType, style: CTAStyle, 
                               ad_content: Dict[str, Any], target_audience: str) -> str:
        """Generate optimized CTA text"""
        template = self.cta_templates[cta_type]
        style_modifier = self.style_modifiers[style]
        
        # Get base text from template
        base_texts = template["texts"]
        
        # Select appropriate text based on style
        if style == CTAStyle.URGENT:
            # Choose more urgent-sounding text
            selected_text = next((text for text in base_texts if any(word in text.lower() for word in ["now", "today", "free"])), base_texts[0])
        elif style == CTAStyle.PROFESSIONAL:
            # Choose more professional text
            selected_text = next((text for text in base_texts if any(word in text.lower() for word in ["professional", "expert", "advanced"])), base_texts[0])
        else:
            selected_text = base_texts[0]
        
        # Add style modifiers
        if style == CTAStyle.URGENT and "!" not in selected_text:
            selected_text += "!"
        elif style == CTAStyle.INTRIGUING and "?" not in selected_text:
            selected_text += "?"
        
        return selected_text

    def _calculate_conversion_score(self, cta_text: str, style: CTAStyle, cta_type: CTAType) -> float:
        """Calculate conversion score for CTA"""
        base_score = self.cta_templates[cta_type]["conversion_score"]
        
        # Style modifiers
        style_multipliers = {
            CTAStyle.URGENT: 1.1,
            CTAStyle.PROFESSIONAL: 1.05,
            CTAStyle.FRIENDLY: 1.0,
            CTAStyle.AUTHORITATIVE: 1.08,
            CTAStyle.INTRIGUING: 1.06,
            CTAStyle.PLAYFUL: 0.95
        }
        
        # Length penalty (too long or too short)
        if len(cta_text) > 20:
            length_penalty = 0.9
        elif len(cta_text) < 5:
            length_penalty = 0.95
        else:
            length_penalty = 1.0
        
        # Calculate final score
        final_score = base_score * style_multipliers.get(style, 1.0) * length_penalty
        
        return min(1.0, final_score)

    def _generate_alternatives(self, cta_type: CTAType, style: CTAStyle) -> List[str]:
        """Generate alternative CTA texts"""
        template = self.cta_templates[cta_type]
        style_modifier = self.style_modifiers[style]
        
        alternatives = []
        for text in template["texts"][:3]:  # Top 3 alternatives
            if style == CTAStyle.URGENT and "!" not in text:
                alternatives.append(text + "!")
            elif style == CTAStyle.INTRIGUING and "?" not in text:
                alternatives.append(text + "?")
            else:
                alternatives.append(text)
        
        return alternatives

    def _get_best_practices(self, cta_type: CTAType, style: CTAStyle) -> List[str]:
        """Get best practices for CTA"""
        practices = self.best_practices["general"].copy()
        practices.extend(self.best_practices["trading_platform"])
        practices.extend(self.best_practices["compliance"])
        
        # Style-specific practices
        if style == CTAStyle.URGENT:
            practices.append("Use time-sensitive language carefully")
            practices.append("Avoid creating false urgency")
        elif style == CTAStyle.PROFESSIONAL:
            practices.append("Maintain professional tone throughout")
            practices.append("Use industry-appropriate language")
        
        return practices

    def _is_platform_optimized(self, cta_text: str, platform: str) -> bool:
        """Check if CTA is optimized for platform"""
        platform_limits = {
            "twitter": 20,  # Shorter CTAs for Twitter
            "instagram": 30,  # Instagram allows longer CTAs
            "facebook": 25,
            "linkedin": 30
        }
        
        max_length = platform_limits.get(platform.lower(), 25)
        return len(cta_text) <= max_length

    def _determine_urgency_level(self, style: CTAStyle, cta_text: str) -> str:
        """Determine urgency level of CTA"""
        if style == CTAStyle.URGENT or "!" in cta_text:
            return "high"
        elif any(word in cta_text.lower() for word in ["now", "today", "limited"]):
            return "medium"
        else:
            return "low"

    def get_cta_recommendations(self, optimized_cta: OptimizedCTA) -> List[str]:
        """Get recommendations for CTA optimization"""
        recommendations = []
        
        if optimized_cta.conversion_score < 0.7:
            recommendations.append("Consider using more action-oriented language")
        
        if optimized_cta.urgency_level == "high":
            recommendations.append("High urgency - ensure it's appropriate for trading platform")
        
        if not optimized_cta.platform_optimized:
            recommendations.append("Consider shortening for better platform compatibility")
        
        if optimized_cta.style == CTAStyle.URGENT:
            recommendations.append("Monitor for compliance with trading regulations")
        
        return recommendations

# Create singleton instance
cta_optimization_service = CTAOptimizationService()
