"""
Platform-Specific Formatting Service
Handles formatting of ads for different social media platforms.
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class Platform(Enum):
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    TWITTER = "twitter"
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    GOOGLE_ADS = "google_ads"

@dataclass
class PlatformConstraints:
    max_characters: int
    max_hashtags: int
    max_mentions: int
    image_required: bool
    video_supported: bool
    link_preview: bool
    emoji_supported: bool
    call_to_action_required: bool

@dataclass
class FormattedAd:
    platform: Platform
    headline: str
    description: str
    call_to_action: str
    hashtags: List[str]
    mentions: List[str]
    character_count: int
    compliance_score: float
    formatting_notes: List[str]

class PlatformFormattingService:
    def __init__(self):
        self.platform_constraints = {
            Platform.FACEBOOK: PlatformConstraints(
                max_characters=2200,
                max_hashtags=5,
                max_mentions=3,
                image_required=False,
                video_supported=True,
                link_preview=True,
                emoji_supported=True,
                call_to_action_required=True
            ),
            Platform.INSTAGRAM: PlatformConstraints(
                max_characters=2200,
                max_hashtags=30,
                max_mentions=5,
                image_required=True,
                video_supported=True,
                link_preview=False,
                emoji_supported=True,
                call_to_action_required=False
            ),
            Platform.LINKEDIN: PlatformConstraints(
                max_characters=3000,
                max_hashtags=5,
                max_mentions=3,
                image_required=False,
                video_supported=True,
                link_preview=True,
                emoji_supported=True,
                call_to_action_required=True
            ),
            Platform.TWITTER: PlatformConstraints(
                max_characters=280,
                max_hashtags=3,
                max_mentions=2,
                image_required=False,
                video_supported=True,
                link_preview=True,
                emoji_supported=True,
                call_to_action_required=False
            ),
            Platform.TIKTOK: PlatformConstraints(
                max_characters=2200,
                max_hashtags=10,
                max_mentions=3,
                image_required=False,
                video_supported=True,
                link_preview=False,
                emoji_supported=True,
                call_to_action_required=False
            ),
            Platform.YOUTUBE: PlatformConstraints(
                max_characters=5000,
                max_hashtags=15,
                max_mentions=5,
                image_required=False,
                video_supported=True,
                link_preview=True,
                emoji_supported=True,
                call_to_action_required=True
            ),
            Platform.GOOGLE_ADS: PlatformConstraints(
                max_characters=90,  # Headline
                max_hashtags=0,
                max_mentions=0,
                image_required=False,
                video_supported=True,
                link_preview=False,
                emoji_supported=False,
                call_to_action_required=True
            )
        }
        
        self.platform_hashtags = {
            Platform.FACEBOOK: ["#Trading", "#Finance", "#Investment", "#LearnToTrade"],
            Platform.INSTAGRAM: ["#Trading", "#Finance", "#Investment", "#LearnToTrade", "#TradingLife", "#FinancialFreedom"],
            Platform.LINKEDIN: ["#Trading", "#Finance", "#Investment", "#ProfessionalDevelopment"],
            Platform.TWITTER: ["#Trading", "#Finance", "#Investment"],
            Platform.TIKTOK: ["#Trading", "#Finance", "#Investment", "#LearnToTrade", "#TradingTips"],
            Platform.YOUTUBE: ["#Trading", "#Finance", "#Investment", "#LearnToTrade", "#TradingEducation"],
            Platform.GOOGLE_ADS: []
        }
        
        self.platform_cta_options = {
            Platform.FACEBOOK: ["Learn More", "Sign Up", "Get Started", "Download Now", "Shop Now"],
            Platform.INSTAGRAM: ["Swipe Up", "Link in Bio", "DM for Info", "Learn More"],
            Platform.LINKEDIN: ["Learn More", "Connect", "Follow", "Get Started", "Download"],
            Platform.TWITTER: ["Learn More", "Sign Up", "Get Started", "Read More"],
            Platform.TIKTOK: ["Learn More", "Follow", "Get Started", "Check Bio"],
            Platform.YOUTUBE: ["Subscribe", "Learn More", "Get Started", "Download Now"],
            Platform.GOOGLE_ADS: ["Learn More", "Sign Up", "Get Started", "Download Now", "Shop Now"]
        }

    def format_ad_for_platform(self, ad_content: Dict[str, Any], platform: Platform) -> FormattedAd:
        """Format ad content for a specific platform"""
        constraints = self.platform_constraints[platform]
        
        # Extract original content
        headline = ad_content.get("headline", "")
        description = ad_content.get("description", "")
        cta = ad_content.get("cta", "")
        
        # Format headline
        formatted_headline = self._format_headline(headline, platform, constraints)
        
        # Format description
        formatted_description = self._format_description(description, platform, constraints)
        
        # Format call-to-action
        formatted_cta = self._format_cta(cta, platform, constraints)
        
        # Add platform-specific hashtags
        hashtags = self._add_platform_hashtags(platform, constraints)
        
        # Add mentions (if applicable)
        mentions = self._add_mentions(platform, constraints)
        
        # Calculate character count
        total_text = f"{formatted_headline} {formatted_description} {formatted_cta}"
        character_count = len(total_text)
        
        # Calculate compliance score
        compliance_score = self._calculate_compliance_score(formatted_headline, formatted_description, formatted_cta)
        
        # Generate formatting notes
        formatting_notes = self._generate_formatting_notes(
            platform, constraints, character_count, compliance_score
        )
        
        return FormattedAd(
            platform=platform,
            headline=formatted_headline,
            description=formatted_description,
            call_to_action=formatted_cta,
            hashtags=hashtags,
            mentions=mentions,
            character_count=character_count,
            compliance_score=compliance_score,
            formatting_notes=formatting_notes
        )

    def _format_headline(self, headline: str, platform: Platform, constraints: PlatformConstraints) -> str:
        """Format headline for platform"""
        if platform == Platform.GOOGLE_ADS:
            # Google Ads has strict character limits
            return headline[:constraints.max_characters]
        elif platform == Platform.TWITTER:
            # Twitter needs shorter headlines
            return headline[:100]
        else:
            return headline

    def _format_description(self, description: str, platform: Platform, constraints: PlatformConstraints) -> str:
        """Format description for platform"""
        if platform == Platform.TWITTER:
            # Twitter has strict character limits
            max_desc_length = constraints.max_characters - 100  # Reserve space for headline
            return description[:max_desc_length]
        elif platform == Platform.INSTAGRAM:
            # Instagram allows longer descriptions
            return description
        else:
            return description

    def _format_cta(self, cta: str, platform: Platform, constraints: PlatformConstraints) -> str:
        """Format call-to-action for platform"""
        if not cta and constraints.call_to_action_required:
            # Use platform-specific CTA if none provided
            cta_options = self.platform_cta_options[platform]
            return cta_options[0] if cta_options else "Learn More"
        
        if platform == Platform.INSTAGRAM:
            # Instagram-specific CTAs
            if "link" in cta.lower():
                return "Link in bio"
            elif "swipe" in cta.lower():
                return "Swipe up"
        
        return cta

    def _add_platform_hashtags(self, platform: Platform, constraints: PlatformConstraints) -> List[str]:
        """Add platform-specific hashtags"""
        hashtags = self.platform_hashtags[platform]
        return hashtags[:constraints.max_hashtags]

    def _add_mentions(self, platform: Platform, constraints: PlatformConstraints) -> List[str]:
        """Add platform-specific mentions"""
        # For now, return empty list - can be extended based on requirements
        return []

    def _calculate_compliance_score(self, headline: str, description: str, cta: str) -> float:
        """Calculate compliance score for formatted content"""
        # Simple compliance check - can be enhanced with actual compliance service
        content = f"{headline} {description} {cta}".lower()
        
        # Check for prohibited words
        prohibited_words = ["guaranteed", "risk-free", "get rich quick", "safe winning"]
        violations = sum(1 for word in prohibited_words if word in content)
        
        # Calculate score (100 - violations * 20)
        score = max(0, 100 - violations * 20)
        return score

    def _generate_formatting_notes(self, platform: Platform, constraints: PlatformConstraints, 
                                 character_count: int, compliance_score: float) -> List[str]:
        """Generate formatting notes and recommendations"""
        notes = []
        
        if character_count > constraints.max_characters:
            notes.append(f"⚠️ Content exceeds {platform.value} character limit ({character_count}/{constraints.max_characters})")
        
        if compliance_score < 70:
            notes.append("⚠️ Low compliance score - review content for violations")
        
        if constraints.image_required:
            notes.append("📸 Image required for this platform")
        
        if constraints.video_supported:
            notes.append("🎥 Video content supported")
        
        if not constraints.emoji_supported:
            notes.append("🚫 Emojis not supported on this platform")
        
        if constraints.call_to_action_required and not notes:
            notes.append("✅ CTA required and present")
        
        return notes

    def get_all_platform_formats(self, ad_content: Dict[str, Any]) -> Dict[Platform, FormattedAd]:
        """Get formatted versions for all platforms"""
        formatted_ads = {}
        for platform in Platform:
            formatted_ads[platform] = self.format_ad_for_platform(ad_content, platform)
        return formatted_ads

    def get_platform_recommendations(self, platform: Platform) -> List[str]:
        """Get recommendations for a specific platform"""
        recommendations = {
            Platform.FACEBOOK: [
                "Use engaging visuals and videos",
                "Include clear call-to-action buttons",
                "Target specific demographics",
                "Use Facebook's native video format"
            ],
            Platform.INSTAGRAM: [
                "High-quality images are essential",
                "Use Instagram Stories for engagement",
                "Include relevant hashtags (up to 30)",
                "Post during peak engagement hours"
            ],
            Platform.LINKEDIN: [
                "Professional tone and imagery",
                "Focus on business benefits",
                "Use LinkedIn's native video",
                "Target professional demographics"
            ],
            Platform.TWITTER: [
                "Keep content concise and punchy",
                "Use trending hashtags",
                "Engage with replies quickly",
                "Post during business hours"
            ],
            Platform.TIKTOK: [
                "Create engaging short videos",
                "Use trending sounds and effects",
                "Keep content authentic and fun",
                "Post consistently for algorithm favor"
            ],
            Platform.YOUTUBE: [
                "Create educational video content",
                "Use compelling thumbnails",
                "Include clear video descriptions",
                "Encourage subscriptions and engagement"
            ],
            Platform.GOOGLE_ADS: [
                "Focus on search intent",
                "Use relevant keywords",
                "Create compelling ad copy",
                "Test different headlines and descriptions"
            ]
        }
        
        return recommendations.get(platform, [])

# Create singleton instance
platform_formatting_service = PlatformFormattingService()
