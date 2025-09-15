"""
Emotional Analysis Service for Trading Platform Ads
Analyzes emotional triggers and psychological factors in ad content.
"""

import logging
import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class EmotionalTrigger(Enum):
    FEAR_OF_MISSING_OUT = "fomo"
    GREED = "greed"
    FEAR = "fear"
    CURIOSITY = "curiosity"
    PRIDE = "pride"
    SECURITY = "security"
    ACHIEVEMENT = "achievement"
    BELONGING = "belonging"
    CONTROL = "control"
    EDUCATION = "education"

class EmotionalIntensity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EXTREME = "extreme"

@dataclass
class EmotionalAnalysis:
    primary_trigger: EmotionalTrigger
    secondary_triggers: List[EmotionalTrigger]
    intensity: EmotionalIntensity
    confidence_score: float
    psychological_factors: List[str]
    target_emotions: List[str]
    risk_level: str  # "safe", "moderate", "high", "dangerous"

class EmotionalAnalysisService:
    def __init__(self):
        self.emotional_patterns = {
            EmotionalTrigger.FEAR_OF_MISSING_OUT: [
                r'\b(don\'t\s+miss\s+out|limited\s+time|act\s+now|urgent|exclusive)\b',
                r'\b(once\s+in\s+a\s+lifetime|never\s+before|last\s+chance)\b',
                r'\b(while\s+supplies\s+last|first\s+come\s+first\s+serve)\b'
            ],
            EmotionalTrigger.GREED: [
                r'\b(make\s+money|earn\s+profit|get\s+rich|wealth|fortune)\b',
                r'\b(guaranteed\s+profit|sure\s+win|easy\s+money)\b',
                r'\b(beat\s+the\s+market|outperform|higher\s+returns)\b'
            ],
            EmotionalTrigger.FEAR: [
                r'\b(risk|danger|lose\s+money|market\s+crash|volatility)\b',
                r'\b(protect\s+your|secure\s+your|safeguard)\b',
                r'\b(avoid\s+losses|prevent\s+disaster)\b'
            ],
            EmotionalTrigger.CURIOSITY: [
                r'\b(discover|learn\s+how|find\s+out|reveal|secret)\b',
                r'\b(what\s+if|imagine|unlock|hidden)\b',
                r'\b(insider\s+tip|exclusive\s+access|behind\s+the\s+scenes)\b'
            ],
            EmotionalTrigger.PRIDE: [
                r'\b(successful|winner|champion|elite|expert)\b',
                r'\b(proven\s+track\s+record|top\s+performer|leading)\b',
                r'\b(join\s+the\s+elite|exclusive\s+club|premium)\b'
            ],
            EmotionalTrigger.SECURITY: [
                r'\b(safe|secure|stable|reliable|trusted)\b',
                r'\b(peace\s+of\s+mind|financial\s+security|protection)\b',
                r'\b(guaranteed|insured|backed\s+by)\b'
            ],
            EmotionalTrigger.ACHIEVEMENT: [
                r'\b(achieve|accomplish|reach\s+goals|success|victory)\b',
                r'\b(master|expert|professional|advanced)\b',
                r'\b(breakthrough|milestone|progress)\b'
            ],
            EmotionalTrigger.BELONGING: [
                r'\b(community|join\s+us|together|team|family)\b',
                r'\b(like-minded|shared\s+values|belong)\b',
                r'\b(connect\s+with|network|support\s+group)\b'
            ],
            EmotionalTrigger.CONTROL: [
                r'\b(take\s+control|manage|command|power|authority)\b',
                r'\b(your\s+choice|decide|choose|freedom)\b',
                r'\b(independent|self-directed|autonomous)\b'
            ],
            EmotionalTrigger.EDUCATION: [
                r'\b(learn|study|education|knowledge|skill)\b',
                r'\b(understand|master|develop|improve)\b',
                r'\b(teaching|training|course|tutorial)\b'
            ]
        }
        
        self.intensity_indicators = {
            EmotionalIntensity.LOW: [
                r'\b(maybe|perhaps|consider|explore|discover)\b',
                r'\b(learn\s+about|find\s+out|understand)\b'
            ],
            EmotionalIntensity.MEDIUM: [
                r'\b(important|valuable|beneficial|useful)\b',
                r'\b(opportunity|chance|possibility)\b'
            ],
            EmotionalIntensity.HIGH: [
                r'\b(urgent|critical|essential|vital)\b',
                r'\b(must|need|require|demand)\b'
            ],
            EmotionalIntensity.EXTREME: [
                r'\b(emergency|crisis|disaster|catastrophe)\b',
                r'\b(immediately|right\s+now|instantly)\b'
            ]
        }
        
        self.psychological_factors = {
            "scarcity": [r'\b(limited|exclusive|rare|few|only)\b'],
            "authority": [r'\b(expert|professional|certified|proven)\b'],
            "social_proof": [r'\b(thousands|millions|everyone|popular)\b'],
            "reciprocity": [r'\b(free|gift|bonus|complimentary)\b'],
            "commitment": [r'\b(join|sign\s+up|register|commit)\b'],
            "consistency": [r'\b(always|never|consistent|reliable)\b']
        }

    def analyze_emotional_triggers(self, content: str) -> EmotionalAnalysis:
        """Analyze emotional triggers in the given content"""
        if not content or not isinstance(content, str):
            return self._create_default_analysis()
        
        content_lower = content.lower()
        trigger_scores = {}
        intensity_scores = {}
        psychological_scores = {}
        
        # Analyze emotional triggers
        for trigger, patterns in self.emotional_patterns.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, content_lower, re.IGNORECASE))
                score += matches
            trigger_scores[trigger] = score
        
        # Analyze intensity
        for intensity, patterns in self.intensity_indicators.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, content_lower, re.IGNORECASE))
                score += matches
            intensity_scores[intensity] = score
        
        # Analyze psychological factors
        for factor, patterns in self.psychological_factors.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, content_lower, re.IGNORECASE))
                score += matches
            psychological_scores[factor] = score
        
        # Determine primary trigger
        primary_trigger = max(trigger_scores, key=trigger_scores.get) if trigger_scores else EmotionalTrigger.EDUCATION
        
        # Get secondary triggers (top 3 excluding primary)
        sorted_triggers = sorted(trigger_scores.items(), key=lambda x: x[1], reverse=True)
        secondary_triggers = [trigger for trigger, score in sorted_triggers[1:4] if score > 0]
        
        # Determine intensity
        intensity = max(intensity_scores, key=intensity_scores.get) if intensity_scores else EmotionalIntensity.LOW
        
        # Calculate confidence score
        total_matches = sum(trigger_scores.values())
        confidence_score = min(total_matches / 10.0, 1.0)  # Normalize to 0-1
        
        # Get psychological factors
        active_factors = [factor for factor, score in psychological_scores.items() if score > 0]
        
        # Determine target emotions
        target_emotions = self._determine_target_emotions(primary_trigger, secondary_triggers)
        
        # Assess risk level
        risk_level = self._assess_risk_level(primary_trigger, intensity, active_factors)
        
        return EmotionalAnalysis(
            primary_trigger=primary_trigger,
            secondary_triggers=secondary_triggers,
            intensity=intensity,
            confidence_score=confidence_score,
            psychological_factors=active_factors,
            target_emotions=target_emotions,
            risk_level=risk_level
        )

    def _determine_target_emotions(self, primary: EmotionalTrigger, secondary: List[EmotionalTrigger]) -> List[str]:
        """Determine target emotions based on triggers"""
        emotions = []
        
        if primary == EmotionalTrigger.FEAR_OF_MISSING_OUT:
            emotions.extend(["urgency", "anxiety", "excitement"])
        elif primary == EmotionalTrigger.GREED:
            emotions.extend(["desire", "ambition", "envy"])
        elif primary == EmotionalTrigger.FEAR:
            emotions.extend(["worry", "concern", "protection"])
        elif primary == EmotionalTrigger.CURIOSITY:
            emotions.extend(["interest", "wonder", "intrigue"])
        elif primary == EmotionalTrigger.PRIDE:
            emotions.extend(["confidence", "satisfaction", "status"])
        elif primary == EmotionalTrigger.SECURITY:
            emotions.extend(["calm", "trust", "stability"])
        elif primary == EmotionalTrigger.ACHIEVEMENT:
            emotions.extend(["motivation", "determination", "success"])
        elif primary == EmotionalTrigger.BELONGING:
            emotions.extend(["connection", "acceptance", "community"])
        elif primary == EmotionalTrigger.CONTROL:
            emotions.extend(["power", "independence", "freedom"])
        elif primary == EmotionalTrigger.EDUCATION:
            emotions.extend(["growth", "learning", "improvement"])
        
        return emotions

    def _assess_risk_level(self, primary: EmotionalTrigger, intensity: EmotionalIntensity, factors: List[str]) -> str:
        """Assess risk level based on triggers and intensity"""
        high_risk_triggers = [EmotionalTrigger.GREED, EmotionalTrigger.FEAR_OF_MISSING_OUT]
        high_risk_factors = ["scarcity", "authority"]
        
        if primary in high_risk_triggers and intensity in [EmotionalIntensity.HIGH, EmotionalIntensity.EXTREME]:
            return "dangerous"
        elif primary in high_risk_triggers or intensity == EmotionalIntensity.HIGH:
            return "high"
        elif any(factor in high_risk_factors for factor in factors):
            return "moderate"
        else:
            return "safe"

    def _create_default_analysis(self) -> EmotionalAnalysis:
        """Create default analysis for invalid content"""
        return EmotionalAnalysis(
            primary_trigger=EmotionalTrigger.EDUCATION,
            secondary_triggers=[],
            intensity=EmotionalIntensity.LOW,
            confidence_score=0.0,
            psychological_factors=[],
            target_emotions=["learning", "growth"],
            risk_level="safe"
        )

    def get_emotional_recommendations(self, analysis: EmotionalAnalysis) -> List[str]:
        """Get recommendations based on emotional analysis"""
        recommendations = []
        
        if analysis.risk_level == "dangerous":
            recommendations.append("⚠️ HIGH RISK: Content uses dangerous emotional triggers")
            recommendations.append("Consider reducing intensity and focusing on education")
        elif analysis.risk_level == "high":
            recommendations.append("⚠️ MODERATE RISK: Monitor for compliance issues")
            recommendations.append("Balance emotional appeal with responsible messaging")
        
        if analysis.primary_trigger == EmotionalTrigger.EDUCATION:
            recommendations.append("✅ Good: Focus on education and learning")
        elif analysis.primary_trigger in [EmotionalTrigger.GREED, EmotionalTrigger.FEAR_OF_MISSING_OUT]:
            recommendations.append("⚠️ Consider: Reduce greed/FOMO triggers for compliance")
        
        if analysis.intensity == EmotionalIntensity.EXTREME:
            recommendations.append("⚠️ Reduce intensity for better compliance")
        
        if "scarcity" in analysis.psychological_factors:
            recommendations.append("⚠️ Scarcity tactics may violate compliance rules")
        
        return recommendations

# Create singleton instance
emotional_analysis_service = EmotionalAnalysisService()
