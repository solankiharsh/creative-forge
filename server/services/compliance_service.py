"""
Enhanced Brand Compliance Service for Trading Platform
Handles real-time compliance checking, automated scoring, violation alerts, and audit trail.
"""

import re
import logging
import json
import asyncio
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime, timezone
import uuid

logger = logging.getLogger(__name__)

class ComplianceLevel(Enum):
    GREEN = "green"      # 90-100% compliant
    YELLOW = "yellow"    # 70-89% compliant  
    RED = "red"          # 0-69% compliant
    BLOCKED = "blocked"  # Contains prohibited content

@dataclass
class ComplianceResult:
    level: ComplianceLevel
    score: int
    violations: List[str]
    suggestions: List[str]
    is_compliant: bool
    required_disclaimers: List[str]
    timestamp: str
    content_id: str
    content_type: str

@dataclass
class ComplianceAlert:
    id: str
    content_id: str
    content_type: str
    alert_type: str  # 'violation', 'blocked', 'score_low'
    severity: str    # 'low', 'medium', 'high', 'critical'
    message: str
    violations: List[str]
    timestamp: str
    resolved: bool = False

@dataclass
class ComplianceAuditEntry:
    id: str
    content_id: str
    content_type: str
    action: str  # 'check', 'validate', 'alert', 'resolve'
    result: Optional[ComplianceResult]
    user_id: Optional[str] = None
    timestamp: str = None
    metadata: Optional[Dict[str, Any]] = None

class ComplianceService:
    def __init__(self):
        self.prohibited_phrases = [
            # Financial promises
            r'\b(guaranteed|guarantee)\s+(profit|profits|return|returns|win|wins|success)\b',
            r'\b(risk-free|risk free)\s+(trading|investment|investing)\b',
            r'\b(safe|safely)\s+(trading|investment|investing|win|winning)\b',
            r'\b(sure|certain)\s+(win|wins|profit|profits|success)\b',
            
            # Get rich quick
            r'\b(get\s+rich\s+quick|get\s+rich\s+fast|instant\s+wealth|overnight\s+success)\b',
            r'\b(easy\s+money|quick\s+money|fast\s+money)\b',
            r'\b(make\s+money\s+fast|earn\s+money\s+quickly)\b',
            
            # Market manipulation claims
            r'\b(beat\s+the\s+market|outperform\s+the\s+market)\b',
            r'\b(insider\s+tips?|secret\s+strateg(?:y|ies))\b',
            r'\b(hidden\s+secrets?|exclusive\s+secrets?)\b',
            
            # Emotional manipulation
            r'\b(don\'t\s+miss\s+out|don\'t\s+miss\s+this)\b',
            r'\b(limited\s+time|act\s+now|urgent)\b',
            r'\b(once\s+in\s+a\s+lifetime|never\s+before)\b',
            
            # Unrealistic expectations
            r'\b(guaranteed\s+success|sure\s+thing|can\'t\s+lose)\b',
            r'\b(no\s+risk|zero\s+risk|eliminate\s+risk)\b',
        ]
        
        self.required_disclaimers = [
            r'\b(trading\s+involves\s+risk|trading\s+has\s+risk)\b',
            r'\b(past\s+performance\s+doesn\'t\s+guarantee|past\s+results\s+don\'t\s+guarantee)\b',
            r'\b(only\s+invest\s+what\s+you\s+can\s+afford|invest\s+responsibly)\b',
            r'\b(trade\s+responsibly|responsible\s+trading)\b',
        ]
        
        self.compliance_safe_phrases = [
            r'\b(learn\s+to\s+trade|learning\s+to\s+trade)\b',
            r'\b(build\s+(?:your\s+)?skills?|develop\s+(?:your\s+)?skills?)\b',
            r'\b(make\s+informed\s+decisions?|informed\s+trading)\b',
            r'\b(trade\s+responsibly|responsible\s+trading)\b',
            r'\b(educational\s+content|education\s+and\s+learning)\b',
            r'\b(risk\s+management|manage\s+risk)\b',
            r'\b(long-term\s+success|sustainable\s+growth)\b',
        ]
        
        # Real-time monitoring
        self.active_alerts: Dict[str, ComplianceAlert] = {}
        self.audit_trail: List[ComplianceAuditEntry] = []
        self.alert_callbacks: List[Callable[[ComplianceAlert], None]] = []
        
        # Automated scoring thresholds
        self.scoring_thresholds = {
            'green': 90,
            'yellow': 70,
            'red': 0,
            'blocked': -1
        }
        
        # Alert thresholds
        self.alert_thresholds = {
            'score_low': 60,
            'violation_count': 2,
            'blocked_content': 0
        }

    async def check_compliance_realtime(self, content: str, content_type: str = "general", 
                                      content_id: str = None, user_id: str = None) -> ComplianceResult:
        """Real-time compliance checking with automated alerts and audit trail"""
        if not content_id:
            content_id = str(uuid.uuid4())
        
        # Perform compliance check
        result = self.check_compliance(content, content_type, content_id)
        
        # Create audit entry
        audit_entry = ComplianceAuditEntry(
            id=str(uuid.uuid4()),
            content_id=content_id,
            content_type=content_type,
            action='check',
            result=result,
            user_id=user_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            metadata={'content_length': len(content)}
        )
        
        # Add to audit trail
        self.audit_trail.append(audit_entry)
        
        # Check for alerts
        await self._check_and_create_alerts(result, content_id, content_type)
        
        return result

    def check_compliance(self, content: str, content_type: str = "general", content_id: str = None) -> ComplianceResult:
        """Check content compliance and return detailed results"""
        if not content or not isinstance(content, str):
            return ComplianceResult(
                level=ComplianceLevel.RED,
                score=0,
                violations=["Empty or invalid content"],
                suggestions=["Provide valid content for compliance checking"],
                is_compliant=False,
                required_disclaimers=[],
                timestamp=datetime.now(timezone.utc).isoformat(),
                content_id=content_id or str(uuid.uuid4()),
                content_type=content_type
            )
        
        content_lower = content.lower()
        violations = []
        safe_phrases = 0
        
        # Check for prohibited phrases
        for pattern in self.prohibited_phrases:
            if re.search(pattern, content_lower, re.IGNORECASE):
                violations.append(f"Contains prohibited phrase: {pattern}")
        
        # Count compliance-safe phrases
        for pattern in self.compliance_safe_phrases:
            if re.search(pattern, content_lower, re.IGNORECASE):
                safe_phrases += 1
        
        # Check for required disclaimers
        missing_disclaimers = []
        for pattern in self.required_disclaimers:
            if not re.search(pattern, content_lower, re.IGNORECASE):
                missing_disclaimers.append(pattern)
        
        # Calculate compliance score
        score = self._calculate_score(violations, safe_phrases, content_type)
        level = self._determine_level(score, violations)
        
        # Generate suggestions
        suggestions = self._generate_suggestions(violations, safe_phrases, content_type)
        
        return ComplianceResult(
            level=level,
            score=score,
            violations=violations,
            suggestions=suggestions,
            is_compliant=level in [ComplianceLevel.GREEN, ComplianceLevel.YELLOW],
            required_disclaimers=missing_disclaimers,
            timestamp=datetime.now(timezone.utc).isoformat(),
            content_id=content_id or str(uuid.uuid4()),
            content_type=content_type
        )

    async def _check_and_create_alerts(self, result: ComplianceResult, content_id: str, content_type: str):
        """Check compliance result and create alerts if necessary"""
        alerts_to_create = []
        
        # Check for blocked content
        if result.level == ComplianceLevel.BLOCKED:
            alert = ComplianceAlert(
                id=str(uuid.uuid4()),
                content_id=content_id,
                content_type=content_type,
                alert_type='blocked',
                severity='critical',
                message=f"Content blocked due to prohibited phrases",
                violations=result.violations,
                timestamp=datetime.now(timezone.utc).isoformat()
            )
            alerts_to_create.append(alert)
        
        # Check for low score
        elif result.score < self.alert_thresholds['score_low']:
            alert = ComplianceAlert(
                id=str(uuid.uuid4()),
                content_id=content_id,
                content_type=content_type,
                alert_type='score_low',
                severity='high',
                message=f"Low compliance score: {result.score}%",
                violations=result.violations,
                timestamp=datetime.now(timezone.utc).isoformat()
            )
            alerts_to_create.append(alert)
        
        # Check for multiple violations
        elif len(result.violations) >= self.alert_thresholds['violation_count']:
            alert = ComplianceAlert(
                id=str(uuid.uuid4()),
                content_id=content_id,
                content_type=content_type,
                alert_type='violation',
                severity='medium',
                message=f"Multiple compliance violations detected: {len(result.violations)}",
                violations=result.violations,
                timestamp=datetime.now(timezone.utc).isoformat()
            )
            alerts_to_create.append(alert)
        
        # Create alerts and notify callbacks
        for alert in alerts_to_create:
            self.active_alerts[alert.id] = alert
            await self._notify_alert_callbacks(alert)
            
            # Add to audit trail
            audit_entry = ComplianceAuditEntry(
                id=str(uuid.uuid4()),
                content_id=content_id,
                content_type=content_type,
                action='alert',
                result=result,
                timestamp=datetime.now(timezone.utc).isoformat(),
                metadata={'alert_id': alert.id, 'alert_type': alert.alert_type}
            )
            self.audit_trail.append(audit_entry)

    async def _notify_alert_callbacks(self, alert: ComplianceAlert):
        """Notify all registered alert callbacks"""
        for callback in self.alert_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(alert)
                else:
                    callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")

    def register_alert_callback(self, callback: Callable[[ComplianceAlert], None]):
        """Register a callback function to be called when alerts are created"""
        self.alert_callbacks.append(callback)

    def resolve_alert(self, alert_id: str, user_id: str = None) -> bool:
        """Mark an alert as resolved"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.resolved = True
            
            # Add to audit trail
            audit_entry = ComplianceAuditEntry(
                id=str(uuid.uuid4()),
                content_id=alert.content_id,
                content_type=alert.content_type,
                action='resolve',
                result=None,
                user_id=user_id,
                timestamp=datetime.now(timezone.utc).isoformat(),
                metadata={'alert_id': alert_id}
            )
            self.audit_trail.append(audit_entry)
            
            return True
        return False

    def get_active_alerts(self, content_type: str = None) -> List[ComplianceAlert]:
        """Get all active (unresolved) alerts, optionally filtered by content type"""
        alerts = [alert for alert in self.active_alerts.values() if not alert.resolved]
        if content_type:
            alerts = [alert for alert in alerts if alert.content_type == content_type]
        return alerts

    def get_audit_trail(self, content_id: str = None, content_type: str = None, 
                       limit: int = 100) -> List[ComplianceAuditEntry]:
        """Get audit trail entries, optionally filtered"""
        entries = self.audit_trail.copy()
        
        if content_id:
            entries = [entry for entry in entries if entry.content_id == content_id]
        if content_type:
            entries = [entry for entry in entries if entry.content_type == content_type]
        
        # Sort by timestamp (newest first) and limit
        entries.sort(key=lambda x: x.timestamp, reverse=True)
        return entries[:limit]

    def get_compliance_stats(self) -> Dict[str, Any]:
        """Get compliance statistics"""
        total_checks = len(self.audit_trail)
        active_alerts = len([a for a in self.active_alerts.values() if not a.resolved])
        
        # Count by level
        level_counts = {'green': 0, 'yellow': 0, 'red': 0, 'blocked': 0}
        for entry in self.audit_trail:
            if entry.result:
                level_counts[entry.result.level.value] += 1
        
        return {
            'total_checks': total_checks,
            'active_alerts': active_alerts,
            'level_distribution': level_counts,
            'compliance_rate': (level_counts['green'] + level_counts['yellow']) / max(total_checks, 1) * 100,
            'last_updated': datetime.now(timezone.utc).isoformat()
        }

    def validate_headlines(self, headlines: List[str]) -> Dict[str, ComplianceResult]:
        """Validate a list of headlines with real-time checking"""
        results = {}
        for i, headline in enumerate(headlines):
            content_id = f"headline_{i+1}"
            results[content_id] = self.check_compliance(headline, "headline", content_id)
        return results

    def validate_social_ads(self, ads: List[Dict[str, Any]]) -> Dict[str, ComplianceResult]:
        """Validate a list of social media ads with real-time checking"""
        results = {}
        for i, ad in enumerate(ads):
            # Check headline
            if "headline" in ad:
                content_id = f"ad_{i+1}_headline"
                results[content_id] = self.check_compliance(ad["headline"], "headline", content_id)
            
            # Check description (formerly 'copy')
            if "description" in ad:
                content_id = f"ad_{i+1}_description"
                results[content_id] = self.check_compliance(ad["description"], "ad", content_id)
            
            # Check CTA
            if "cta" in ad:
                content_id = f"ad_{i+1}_cta"
                results[content_id] = self.check_compliance(ad["cta"], "cta", content_id)

            # Check target_audience
            if "target_audience" in ad:
                content_id = f"ad_{i+1}_audience"
                results[content_id] = self.check_compliance(ad["target_audience"], "audience", content_id)

            # Check emotional_trigger
            if "emotional_trigger" in ad:
                content_id = f"ad_{i+1}_trigger"
                results[content_id] = self.check_compliance(ad["emotional_trigger"], "emotional_trigger", content_id)
        
        return results

    def validate_big_ideas(self, ideas: List[Dict[str, Any]]) -> Dict[str, ComplianceResult]:
        """Validate a list of big ideas with real-time checking"""
        results = {}
        for i, idea in enumerate(ideas):
            # Check concept
            if "concept" in idea:
                content_id = f"idea_{i+1}_concept"
                results[content_id] = self.check_compliance(idea["concept"], "concept", content_id)
            
            # Check tagline
            if "tagline" in idea:
                content_id = f"idea_{i+1}_tagline"
                results[content_id] = self.check_compliance(idea["tagline"], "tagline", content_id)
            
            # Check description
            if "description" in idea:
                content_id = f"idea_{i+1}_description"
                results[content_id] = self.check_compliance(idea["description"], "description", content_id)
        return results

    def _calculate_score(self, violations: List[str], safe_phrases: int, content_type: str) -> int:
        """Calculate compliance score based on violations and safe phrases"""
        base_score = 100
        
        # Deduct points for violations
        violation_penalty = len(violations) * 15
        if violation_penalty > 0:
            base_score -= violation_penalty
        
        # Add points for safe phrases
        safe_bonus = min(safe_phrases * 5, 20)
        base_score += safe_bonus
        
        # Content type adjustments
        if content_type == "headline":
            # Headlines are more critical, stricter scoring
            if violations:
                base_score -= 10
        elif content_type == "ad":
            # Ads need to be very compliant
            if violations:
                base_score -= 15
        
        return max(0, min(100, base_score))

    def _determine_level(self, score: int, violations: List[str]) -> ComplianceLevel:
        """Determine compliance level based on score and violations"""
        if violations and any("prohibited" in v.lower() for v in violations):
            return ComplianceLevel.BLOCKED
        elif score >= 90:
            return ComplianceLevel.GREEN
        elif score >= 70:
            return ComplianceLevel.YELLOW
        else:
            return ComplianceLevel.RED

    def _generate_suggestions(self, violations: List[str], safe_phrases: int, content_type: str) -> List[str]:
        """Generate improvement suggestions based on compliance analysis"""
        suggestions = []
        
        if violations:
            suggestions.extend([
                "Remove or rephrase prohibited phrases",
                "Focus on educational and responsible trading messaging",
                "Avoid guarantees or promises of profits",
                "Emphasize learning and skill development over quick gains"
            ])
        
        if safe_phrases == 0:
            suggestions.append("Include compliance-safe phrases like 'learn to trade' or 'build skills'")
        
        if content_type == "headline":
            suggestions.extend([
                "Focus on education, learning, and responsible trading",
                "Emphasize learning and skill development over quick profits"
            ])
        
        return suggestions

    def get_compliance_rules(self) -> Dict[str, Any]:
        """Get compliance rules for frontend display"""
        return {
            "prohibited_phrases": [
                "Guaranteed profits/returns",
                "Risk-free trading",
                "Get rich quick",
                "Safe winning",
                "Beat the market",
                "Insider tips",
                "Don't miss out",
                "Limited time offers"
            ],
            "required_disclaimers": [
                "Trading involves risk",
                "Past performance doesn't guarantee future results",
                "Only invest what you can afford to lose",
                "Trade responsibly"
            ],
            "compliance_safe_phrases": [
                "Learn to trade",
                "Build skills",
                "Make informed decisions",
                "Trade responsibly",
                "Educational content",
                "Risk management",
                "Long-term success"
            ],
            "scoring": {
                "green": "90-100% - Fully compliant",
                "yellow": "70-89% - Minor issues, needs review",
                "red": "0-69% - Major violations, requires revision",
                "blocked": "Contains prohibited content"
            },
            "alert_thresholds": self.alert_thresholds,
            "scoring_thresholds": self.scoring_thresholds
        }

# Create singleton instance
compliance_service = ComplianceService()
