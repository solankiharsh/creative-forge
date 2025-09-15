"""
Compliance Monitoring Router
Provides API endpoints for real-time compliance monitoring, alerts, and audit trail.
"""

import logging
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from datetime import datetime

from services.compliance_service import compliance_service, ComplianceAlert, ComplianceAuditEntry

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/compliance", tags=["compliance"])

# Pydantic models for API
class ComplianceCheckRequest(BaseModel):
    content: str
    content_type: str = "general"
    content_id: Optional[str] = None
    user_id: Optional[str] = None

class ComplianceCheckResponse(BaseModel):
    level: str
    score: int
    violations: List[str]
    suggestions: List[str]
    is_compliant: bool
    required_disclaimers: List[str]
    timestamp: str
    content_id: str
    content_type: str

class AlertResponse(BaseModel):
    id: str
    content_id: str
    content_type: str
    alert_type: str
    severity: str
    message: str
    violations: List[str]
    timestamp: str
    resolved: bool

class AuditEntryResponse(BaseModel):
    id: str
    content_id: str
    content_type: str
    action: str
    result: Optional[ComplianceCheckResponse]
    user_id: Optional[str]
    timestamp: str
    metadata: Optional[Dict[str, Any]]

class ComplianceStatsResponse(BaseModel):
    total_checks: int
    active_alerts: int
    level_distribution: Dict[str, int]
    compliance_rate: float
    last_updated: str

@router.post("/check", response_model=ComplianceCheckResponse)
async def check_compliance_realtime(request: ComplianceCheckRequest):
    """Check content compliance in real-time with automated alerts"""
    try:
        result = await compliance_service.check_compliance_realtime(
            content=request.content,
            content_type=request.content_type,
            content_id=request.content_id,
            user_id=request.user_id
        )
        
        return ComplianceCheckResponse(
            level=result.level.value,
            score=result.score,
            violations=result.violations,
            suggestions=result.suggestions,
            is_compliant=result.is_compliant,
            required_disclaimers=result.required_disclaimers,
            timestamp=result.timestamp,
            content_id=result.content_id,
            content_type=result.content_type
        )
    except Exception as e:
        logger.error(f"Error checking compliance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/alerts", response_model=List[AlertResponse])
async def get_active_alerts(
    content_type: Optional[str] = Query(None, description="Filter by content type"),
    severity: Optional[str] = Query(None, description="Filter by severity level")
):
    """Get all active compliance alerts"""
    try:
        alerts = compliance_service.get_active_alerts(content_type=content_type)
        
        # Filter by severity if specified
        if severity:
            alerts = [alert for alert in alerts if alert.severity == severity]
        
        return [
            AlertResponse(
                id=alert.id,
                content_id=alert.content_id,
                content_type=alert.content_type,
                alert_type=alert.alert_type,
                severity=alert.severity,
                message=alert.message,
                violations=alert.violations,
                timestamp=alert.timestamp,
                resolved=alert.resolved
            )
            for alert in alerts
        ]
    except Exception as e:
        logger.error(f"Error getting alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: str, user_id: Optional[str] = None):
    """Mark an alert as resolved"""
    try:
        success = compliance_service.resolve_alert(alert_id, user_id)
        if not success:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {"message": "Alert resolved successfully", "alert_id": alert_id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resolving alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/audit", response_model=List[AuditEntryResponse])
async def get_audit_trail(
    content_id: Optional[str] = Query(None, description="Filter by content ID"),
    content_type: Optional[str] = Query(None, description="Filter by content type"),
    limit: int = Query(100, description="Maximum number of entries to return")
):
    """Get compliance audit trail"""
    try:
        entries = compliance_service.get_audit_trail(
            content_id=content_id,
            content_type=content_type,
            limit=limit
        )
        
        return [
            AuditEntryResponse(
                id=entry.id,
                content_id=entry.content_id,
                content_type=entry.content_type,
                action=entry.action,
                result=ComplianceCheckResponse(
                    level=entry.result.level.value,
                    score=entry.result.score,
                    violations=entry.result.violations,
                    suggestions=entry.result.suggestions,
                    is_compliant=entry.result.is_compliant,
                    required_disclaimers=entry.result.required_disclaimers,
                    timestamp=entry.result.timestamp,
                    content_id=entry.result.content_id,
                    content_type=entry.result.content_type
                ) if entry.result else None,
                user_id=entry.user_id,
                timestamp=entry.timestamp,
                metadata=entry.metadata
            )
            for entry in entries
        ]
    except Exception as e:
        logger.error(f"Error getting audit trail: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats", response_model=ComplianceStatsResponse)
async def get_compliance_stats():
    """Get compliance statistics and metrics"""
    try:
        stats = compliance_service.get_compliance_stats()
        
        return ComplianceStatsResponse(
            total_checks=stats['total_checks'],
            active_alerts=stats['active_alerts'],
            level_distribution=stats['level_distribution'],
            compliance_rate=stats['compliance_rate'],
            last_updated=stats['last_updated']
        )
    except Exception as e:
        logger.error(f"Error getting compliance stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/rules")
async def get_compliance_rules():
    """Get compliance rules and guidelines"""
    try:
        return compliance_service.get_compliance_rules()
    except Exception as e:
        logger.error(f"Error getting compliance rules: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/validate/headlines")
async def validate_headlines(headlines: List[str]):
    """Validate a list of headlines"""
    try:
        results = compliance_service.validate_headlines(headlines)
        
        return {
            "results": {
                key: {
                    "level": result.level.value,
                    "score": result.score,
                    "violations": result.violations,
                    "suggestions": result.suggestions,
                    "is_compliant": result.is_compliant,
                    "required_disclaimers": result.required_disclaimers,
                    "timestamp": result.timestamp,
                    "content_id": result.content_id,
                    "content_type": result.content_type
                }
                for key, result in results.items()
            }
        }
    except Exception as e:
        logger.error(f"Error validating headlines: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/validate/social-ads")
async def validate_social_ads(ads: List[Dict[str, Any]]):
    """Validate a list of social media ads"""
    try:
        results = compliance_service.validate_social_ads(ads)
        
        return {
            "results": {
                key: {
                    "level": result.level.value,
                    "score": result.score,
                    "violations": result.violations,
                    "suggestions": result.suggestions,
                    "is_compliant": result.is_compliant,
                    "required_disclaimers": result.required_disclaimers,
                    "timestamp": result.timestamp,
                    "content_id": result.content_id,
                    "content_type": result.content_type
                }
                for key, result in results.items()
            }
        }
    except Exception as e:
        logger.error(f"Error validating social ads: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/validate/big-ideas")
async def validate_big_ideas(ideas: List[Dict[str, Any]]):
    """Validate a list of big ideas"""
    try:
        results = compliance_service.validate_big_ideas(ideas)
        
        return {
            "results": {
                key: {
                    "level": result.level.value,
                    "score": result.score,
                    "violations": result.violations,
                    "suggestions": result.suggestions,
                    "is_compliant": result.is_compliant,
                    "required_disclaimers": result.required_disclaimers,
                    "timestamp": result.timestamp,
                    "content_id": result.content_id,
                    "content_type": result.content_type
                }
                for key, result in results.items()
            }
        }
    except Exception as e:
        logger.error(f"Error validating big ideas: {e}")
        raise HTTPException(status_code=500, detail=str(e))
