"""
Ad Generation Router for Trading Platform
Handles API endpoints for campaign analysis, headline generation, social ads, and big ideas.
"""

import logging
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
import json
import os
import tempfile
from pathlib import Path

from services.claude_service import claude_service
from services.compliance_service import compliance_service
from services.document_service import document_service
from tools.intelligent_headline_tool import enhanced_intelligent_headline_tool

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ad-generation", tags=["ad-generation"])

# Pydantic models for request/response
class CampaignAnalysisRequest(BaseModel):
    campaign_description: str
    context: Optional[Dict[str, Any]] = None

class CampaignAnalysisResponse(BaseModel):
    success: bool
    analysis: Dict[str, Any]
    compliance_check: Dict[str, Any]

class HeadlinesRequest(BaseModel):
    campaign_description: str
    context: Optional[Dict[str, Any]] = None

class HeadlinesResponse(BaseModel):
    success: bool
    headlines: List[str]
    compliance_results: Dict[str, Any]
    method: Optional[str] = None
    quality_score: Optional[float] = None

class SocialAdsRequest(BaseModel):
    campaign_description: str
    headlines: List[str]
    context: Optional[Dict[str, Any]] = None

class SocialAdsResponse(BaseModel):
    success: bool
    ads: List[Dict[str, Any]]
    compliance_results: Dict[str, Any]

class BigIdeasRequest(BaseModel):
    campaign_description: str
    context: Optional[Dict[str, Any]] = None

class BigIdeasResponse(BaseModel):
    success: bool
    big_ideas: List[Dict[str, Any]]
    compliance_results: Dict[str, Any]

class RegenerateRequest(BaseModel):
    campaign_description: str
    previous_content: Dict[str, Any]
    context: Optional[Dict[str, Any]] = None

class RegenerateResponse(BaseModel):
    success: bool
    new_content: Dict[str, Any]
    compliance_results: Dict[str, Any]

@router.post("/campaign/analyze", response_model=CampaignAnalysisResponse)
async def analyze_campaign(request: CampaignAnalysisRequest):
    """Analyze campaign description for context and compliance"""
    try:
        # Check compliance of campaign description
        compliance_result = compliance_service.check_compliance(
            request.campaign_description, 
            "campaign"
        )
        
        # Basic analysis of campaign description
        analysis = {
            "word_count": len(request.campaign_description.split()),
            "char_count": len(request.campaign_description),
            "compliance_score": compliance_result.score,
            "compliance_level": compliance_result.level.value,
            "has_violations": len(compliance_result.violations) > 0,
            "suggestions": compliance_result.suggestions
        }
        
        return CampaignAnalysisResponse(
            success=True,
            analysis=analysis,
            compliance_check={
                "level": compliance_result.level.value,
                "score": compliance_result.score,
                "violations": compliance_result.violations,
                "suggestions": compliance_result.suggestions,
                "is_compliant": compliance_result.is_compliant
            }
        )
        
    except Exception as e:
        logger.error(f"Error analyzing campaign: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/headlines", response_model=HeadlinesResponse)
async def generate_headlines(request: HeadlinesRequest):
    """Generate 10 trading-compliant headlines using enhanced synthesis methodology"""
    try:
        # Use our enhanced intelligent headline tool instead of Claude service
        config = {
            'configurable': {
                'canvas_id': 'ad-generation',
                'session_id': 'ad-generation-session'
            }
        }
        
        # Map the request to our enhanced tool parameters
        result = await enhanced_intelligent_headline_tool(
            campaign_objective="drive_sales",  # Default for trading campaigns
            unique_selling_proposition=request.campaign_description,
            brand_tone="professional",  # Default for trading platforms
            target_audience="traders",
            competitive_context=json.dumps(request.context) if request.context else None,
            synthesis_approach="auto",
            config=config,
            tool_call_id="ad-generation-call"
        )
        
        # Extract headlines from the result
        if result.get("error"):
            raise HTTPException(status_code=500, detail=result["error"])
        
        headlines_data = result.get("headlines", [])
        headlines = [h["headline"] for h in headlines_data if h.get("is_valid", False)]
        
        # If we don't have enough valid headlines, fall back to Claude service
        if len(headlines) < 5:
            logger.warning("Not enough valid headlines from enhanced tool, falling back to Claude service")
            headlines = await claude_service.generate_headlines(
                request.campaign_description,
                request.context
            )
            method = "Claude service (fallback)"
            quality_score = 0.5
        else:
            method = result.get("method", "Enhanced synthesis with embedded intelligence")
            quality_score = result.get("quality_score", 0.0)
        
        # Validate compliance
        compliance_results = compliance_service.validate_headlines(headlines)
        
        return HeadlinesResponse(
            success=True,
            headlines=headlines,
            compliance_results=compliance_results,
            method=method,
            quality_score=quality_score
        )
        
    except Exception as e:
        logger.error(f"Error generating headlines: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/social-ads", response_model=SocialAdsResponse)
async def generate_social_ads(request: SocialAdsRequest):
    """Generate 10 social media ads with visual descriptions"""
    try:
        # Generate social ads using Claude
        ads = await claude_service.generate_social_ads(
            request.campaign_description,
            request.headlines,
            request.context
        )
        
        # Validate compliance
        compliance_results = compliance_service.validate_social_ads(ads)
        
        return SocialAdsResponse(
            success=True,
            ads=ads,
            compliance_results=compliance_results
        )
        
    except Exception as e:
        logger.error(f"Error generating social ads: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/big-ideas", response_model=BigIdeasResponse)
async def generate_big_ideas(request: BigIdeasRequest):
    """Generate 5 big ideas in Apple/Nike style"""
    try:
        # Generate big ideas using Claude
        big_ideas = await claude_service.generate_big_ideas(
            request.campaign_description,
            request.context
        )
        
        # Validate compliance
        compliance_results = compliance_service.validate_big_ideas(big_ideas)
        
        return BigIdeasResponse(
            success=True,
            big_ideas=big_ideas,
            compliance_results=compliance_results
        )
        
    except Exception as e:
        logger.error(f"Error generating big ideas: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/regenerate", response_model=RegenerateResponse)
async def regenerate_content(request: RegenerateRequest):
    """Regenerate content with context memory"""
    try:
        # For now, we'll regenerate based on the previous content type
        # In a full implementation, this would use context memory
        previous_content = request.previous_content
        
        if "headlines" in previous_content:
            # Regenerate headlines
            new_headlines = await claude_service.generate_headlines(
                request.campaign_description,
                request.context
            )
            compliance_results = compliance_service.validate_headlines(new_headlines)
            new_content = {"headlines": new_headlines}
            
        elif "ads" in previous_content:
            # Regenerate social ads
            headlines = previous_content.get("headlines", [])
            new_ads = await claude_service.generate_social_ads(
                request.campaign_description,
                headlines,
                request.context
            )
            compliance_results = compliance_service.validate_social_ads(new_ads)
            new_content = {"ads": new_ads}
            
        elif "big_ideas" in previous_content:
            # Regenerate big ideas
            new_big_ideas = await claude_service.generate_big_ideas(
                request.campaign_description,
                request.context
            )
            compliance_results = compliance_service.validate_big_ideas(new_big_ideas)
            new_content = {"big_ideas": new_big_ideas}
            
        else:
            raise HTTPException(status_code=400, detail="Unknown content type for regeneration")
        
        return RegenerateResponse(
            success=True,
            new_content=new_content,
            compliance_results=compliance_results
        )
        
    except Exception as e:
        logger.error(f"Error regenerating content: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/document/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and analyze document for campaign context"""
    try:
        # Validate file type
        if not file.filename.lower().endswith(('.pdf', '.txt')):
            raise HTTPException(status_code=400, detail="Only PDF and TXT files are supported")
        
        # Add file size validation
        MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
        if hasattr(file, 'size') and file.size > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail="File too large")
            
        # Read file in chunks to prevent memory exhaustion
        content = b''
        while chunk := await file.read(8192):  # Read in 8KB chunks
            if len(content) + len(chunk) > MAX_FILE_SIZE:
                raise HTTPException(status_code=413, detail="File too large")
            content += chunk
        
        # Create temporary file
        # Sanitize filename - extract only the extension
        safe_extension = Path(file.filename).suffix if file.filename else '.tmp'
        if safe_extension not in ['.pdf', '.txt']:
            safe_extension = '.tmp'
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=safe_extension) as temp_file:
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Process document
            result = await document_service.process_document(temp_file_path)
            
            if not result["success"]:
                raise HTTPException(status_code=400, detail=result["error"])
            
            return {
                "success": True,
                "filename": file.filename,
                "analysis": result["analysis"],
                "content_length": len(result["extracted_text"]),
                "content_preview": result["extracted_text"][:100] + "..." if len(result["extracted_text"]) > 100 else result["extracted_text"]
            }
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)
        
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/compliance/rules")
async def get_compliance_rules():
    """Get compliance rules for frontend display"""
    try:
        rules = compliance_service.get_compliance_rules()
        return {"success": True, "rules": rules}
    except Exception as e:
        logger.error(f"Error getting compliance rules: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/compliance/check")
async def check_compliance(content: str, content_type: str = "general"):
    """Check content compliance"""
    try:
        result = compliance_service.check_compliance(content, content_type)
        return {
            "success": True,
            "level": result.level.value,
            "score": result.score,
            "violations": result.violations,
            "suggestions": result.suggestions,
            "is_compliant": result.is_compliant,
            "required_disclaimers": result.required_disclaimers
        }
    except Exception as e:
        logger.error(f"Error checking compliance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Configuration endpoints
@router.get("/config")
async def get_ad_generation_config():
    """Get ad generation configuration"""
    try:
        from services.ad_generation_config import ad_generation_config
        
        config = {
            "enabled": ad_generation_config.get("enabled", True),
            "default_target_audience": ad_generation_config.get("default_target_audience", "beginner_traders"),
            "default_campaign_goal": ad_generation_config.get("default_campaign_goal", "user_acquisition"),
            "max_headlines_per_generation": ad_generation_config.get("max_headlines_per_generation", 10),
            "max_social_ads_per_generation": ad_generation_config.get("max_social_ads_per_generation", 10),
            "max_big_ideas_per_generation": ad_generation_config.get("max_big_ideas_per_generation", 5),
            "strict_compliance_mode": ad_generation_config.get("strict_compliance_mode", True),
            "auto_compliance_check": ad_generation_config.get("auto_compliance_check", True),
            "compliance_score_threshold": ad_generation_config.get("compliance_score_threshold", 70),
            "max_context_memory_items": ad_generation_config.get("max_context_memory_items", 100),
            "context_memory_retention_days": ad_generation_config.get("context_memory_retention_days", 30),
            "max_ab_test_variants": ad_generation_config.get("max_ab_test_variants", 5),
            "default_test_duration_days": ad_generation_config.get("default_test_duration_days", 7)
        }
        
        return config
    except Exception as e:
        logger.error(f"Error getting ad generation config: {e}")
        raise HTTPException(status_code=500, detail="Failed to get configuration")

@router.post("/config")
async def update_ad_generation_config(config: Dict[str, Any]):
    """Update ad generation configuration"""
    try:
        # This would typically update the config file or database
        # For now, we'll just return success
        logger.info(f"Ad generation config updated: {config}")
        return {"status": "success", "message": "Configuration updated successfully"}
    except Exception as e:
        logger.error(f"Error updating ad generation config: {e}")
        raise HTTPException(status_code=500, detail="Failed to update configuration")

@router.get("/compliance/config")
async def get_compliance_config():
    """Get compliance configuration"""
    try:
        from services.ad_generation_config import ad_generation_config
        
        config = {
            "prohibited_phrases": ad_generation_config.get_compliance_rule("prohibited_phrases"),
            "required_disclaimers": ad_generation_config.get_compliance_rule("required_disclaimers"),
            "compliance_safe_phrases": ad_generation_config.get_compliance_rule("compliance_safe_phrases"),
            "scoring_thresholds": {
                "green": ad_generation_config.get_compliance_threshold("green"),
                "yellow": ad_generation_config.get_compliance_threshold("yellow"),
                "red": ad_generation_config.get_compliance_threshold("red")
            }
        }
        
        return config
    except Exception as e:
        logger.error(f"Error getting compliance config: {e}")
        raise HTTPException(status_code=500, detail="Failed to get compliance configuration")

@router.post("/compliance/config")
async def update_compliance_config(config: Dict[str, Any]):
    """Update compliance configuration"""
    try:
        # This would typically update the config file or database
        # For now, we'll just return success
        logger.info(f"Compliance config updated: {config}")
        return {"status": "success", "message": "Compliance configuration updated successfully"}
    except Exception as e:
        logger.error(f"Error updating compliance config: {e}")
        raise HTTPException(status_code=500, detail="Failed to update compliance configuration")

@router.get("/document/config")
async def get_document_processing_config():
    """Get document processing configuration"""
    try:
        from services.ad_generation_config import ad_generation_config
        
        config = {
            "max_file_size_mb": ad_generation_config.get_document_setting("max_file_size_mb", 10),
            "supported_formats": ad_generation_config.get_document_setting("supported_formats", ["pdf", "txt", "docx"]),
            "extract_key_topics": ad_generation_config.get_document_setting("extract_key_topics", True),
            "extract_target_audience": ad_generation_config.get_document_setting("extract_target_audience", True),
            "generate_summary": ad_generation_config.get_document_setting("generate_summary", True),
            "max_summary_length": ad_generation_config.get_document_setting("max_summary_length", 500)
        }
        
        return config
    except Exception as e:
        logger.error(f"Error getting document processing config: {e}")
        raise HTTPException(status_code=500, detail="Failed to get document processing configuration")

@router.post("/document/config")
async def update_document_processing_config(config: Dict[str, Any]):
    """Update document processing configuration"""
    try:
        # This would typically update the config file or database
        # For now, we'll just return success
        logger.info(f"Document processing config updated: {config}")
        return {"status": "success", "message": "Document processing configuration updated successfully"}
    except Exception as e:
        logger.error(f"Error updating document processing config: {e}")
        raise HTTPException(status_code=500, detail="Failed to update document processing configuration")

# Advanced Features Endpoints

@router.post("/analyze-emotional-triggers")
async def analyze_emotional_triggers(request: CampaignAnalysisRequest):
    """Analyze emotional triggers in campaign content"""
    try:
        from services.emotional_analysis_service import emotional_analysis_service
        
        analysis = emotional_analysis_service.analyze_emotional_triggers(request.campaign_description)
        recommendations = emotional_analysis_service.get_emotional_recommendations(analysis)
        
        return {
            "success": True,
            "analysis": {
                "primary_trigger": analysis.primary_trigger.value,
                "secondary_triggers": [trigger.value for trigger in analysis.secondary_triggers],
                "intensity": analysis.intensity.value,
                "confidence_score": analysis.confidence_score,
                "psychological_factors": analysis.psychological_factors,
                "target_emotions": analysis.target_emotions,
                "risk_level": analysis.risk_level
            },
            "recommendations": recommendations
        }
    except Exception as e:
        logger.error(f"Error analyzing emotional triggers: {e}")
        raise HTTPException(status_code=500, detail="Failed to analyze emotional triggers")

@router.post("/format-for-platforms")
async def format_for_platforms(request: CampaignAnalysisRequest):
    """Format ad content for different social media platforms"""
    try:
        from services.platform_formatting_service import platform_formatting_service
        
        # This would typically come from generated ad content
        ad_content = {
            "headline": "Learn Professional Trading",
            "description": "Master the art of trading with our comprehensive course",
            "cta": "Get Started"
        }
        
        formatted_ads = platform_formatting_service.get_all_platform_formats(ad_content)
        
        # Convert to serializable format
        result = {}
        for platform, formatted_ad in formatted_ads.items():
            result[platform.value] = {
                "headline": formatted_ad.headline,
                "description": formatted_ad.description,
                "call_to_action": formatted_ad.call_to_action,
                "hashtags": formatted_ad.hashtags,
                "character_count": formatted_ad.character_count,
                "compliance_score": formatted_ad.compliance_score,
                "formatting_notes": formatted_ad.formatting_notes
            }
        
        return {
            "success": True,
            "formatted_ads": result
        }
    except Exception as e:
        logger.error(f"Error formatting for platforms: {e}")
        raise HTTPException(status_code=500, detail="Failed to format for platforms")

@router.post("/generate-visual-description")
async def generate_visual_description(request: CampaignAnalysisRequest):
    """Generate visual description for ad creatives"""
    try:
        from services.visual_description_service import visual_description_service
        
        # This would typically come from generated ad content
        ad_content = {
            "headline": "Learn Professional Trading",
            "description": "Master the art of trading with our comprehensive course"
        }
        
        target_audience = request.context.get("target_audience", "beginner_traders") if request.context else "beginner_traders"
        platform = request.context.get("platform", "facebook") if request.context else "facebook"
        
        visual_description = visual_description_service.generate_visual_description(
            ad_content, target_audience, platform
        )
        
        visual_brief = visual_description_service.generate_visual_brief(visual_description)
        
        return {
            "success": True,
            "visual_description": {
                "style": visual_description.style.value,
                "color_scheme": visual_description.color_scheme.value,
                "layout": visual_description.layout,
                "typography": visual_description.typography,
                "imagery": visual_description.imagery,
                "composition": visual_description.composition,
                "mood": visual_description.mood,
                "target_audience": visual_description.target_audience,
                "platform_optimized": visual_description.platform_optimized,
                "accessibility_notes": visual_description.accessibility_notes
            },
            "visual_brief": visual_brief
        }
    except Exception as e:
        logger.error(f"Error generating visual description: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate visual description")

@router.post("/optimize-cta")
async def optimize_cta(request: CampaignAnalysisRequest):
    """Optimize call-to-action for better conversion"""
    try:
        from services.cta_optimization_service import cta_optimization_service
        
        # This would typically come from generated ad content
        ad_content = {
            "headline": "Learn Professional Trading",
            "description": "Master the art of trading with our comprehensive course"
        }
        
        original_cta = request.context.get("cta", "Learn More") if request.context else "Learn More"
        target_audience = request.context.get("target_audience", "beginner_traders") if request.context else "beginner_traders"
        platform = request.context.get("platform", "facebook") if request.context else "facebook"
        
        optimized_cta = cta_optimization_service.optimize_cta(
            original_cta, ad_content, target_audience, platform
        )
        
        recommendations = cta_optimization_service.get_cta_recommendations(optimized_cta)
        
        return {
            "success": True,
            "optimized_cta": {
                "cta_type": optimized_cta.cta_type.value,
                "text": optimized_cta.text,
                "style": optimized_cta.style.value,
                "urgency_level": optimized_cta.urgency_level,
                "conversion_score": optimized_cta.conversion_score,
                "alternatives": optimized_cta.alternatives,
                "best_practices": optimized_cta.best_practices,
                "platform_optimized": optimized_cta.platform_optimized
            },
            "recommendations": recommendations
        }
    except Exception as e:
        logger.error(f"Error optimizing CTA: {e}")
        raise HTTPException(status_code=500, detail="Failed to optimize CTA")

# Visual Ad Generation Endpoints

@router.post("/generate-visual-ads")
async def generate_visual_ads_endpoint(request: CampaignAnalysisRequest):
    """Generate complete visual ads with images"""
    try:
        from services.visual_ad_generation_service import visual_ad_generation_service
        
        # Extract parameters
        document_content = request.campaign_description
        optional_text = request.context.get("optional_text", "") if request.context else ""
        target_audience = request.context.get("target_audience", "beginner_traders") if request.context else "beginner_traders"
        num_ads = request.context.get("num_ads", 10) if request.context else 10
        
        # Generate visual ads
        ads = await visual_ad_generation_service.generate_visual_ads(
            document_content=document_content,
            optional_text=optional_text,
            target_audience=target_audience,
            num_ads=num_ads
        )
        
        # Convert to serializable format
        serialized_ads = []
        for ad in ads:
            serialized_ads.append({
                "id": ad.id,
                "concept": {
                    "name": ad.concept.concept_name,
                    "description": ad.concept.description,
                    "visual_style": ad.concept.visual_style,
                    "emotional_trigger": ad.concept.emotional_trigger,
                    "target_audience": ad.concept.target_audience,
                    "inspiration": ad.concept.inspiration
                },
                "content": {
                    "headline": ad.content.headline,
                    "subheadline": ad.content.subheadline,
                    "disclaimer": ad.content.disclaimer,
                    "call_to_action": ad.content.call_to_action,
                    "visual_description": ad.content.visual_description,
                    "aspect_ratio": ad.content.aspect_ratio
                },
                "image_url": ad.image_url,
                "compliance_score": ad.compliance_score,
                "compliance_level": ad.compliance_level,
                "generated_at": ad.generated_at.isoformat() if ad.generated_at else None
            })
        
        return {
            "success": True,
            "ads": serialized_ads,
            "total_generated": len(serialized_ads)
        }
        
    except Exception as e:
        logger.error(f"Error generating visual ads: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate visual ads: {str(e)}")

@router.post("/regenerate-ad-variations")
async def regenerate_ad_variations_endpoint(request: Dict[str, Any]):
    """Generate variations of an existing ad"""
    try:
        from services.visual_ad_generation_service import visual_ad_generation_service
        
        # Extract parameters
        base_ad_data = request.get("base_ad")
        variation_type = request.get("variation_type", "headlines")  # "headlines" or "concepts"
        
        if not base_ad_data:
            raise ValueError("base_ad is required")
        
        # Reconstruct the base ad object
        from services.visual_ad_generation_service import AdConcept, AdContent, GeneratedAd
        from datetime import datetime
        
        concept = AdConcept(
            concept_name=base_ad_data["concept"]["name"],
            description=base_ad_data["concept"]["description"],
            visual_style=base_ad_data["concept"]["visual_style"],
            emotional_trigger=base_ad_data["concept"]["emotional_trigger"],
            target_audience=base_ad_data["concept"]["target_audience"],
            inspiration=base_ad_data["concept"]["inspiration"]
        )
        
        content = AdContent(
            headline=base_ad_data["content"]["headline"],
            subheadline=base_ad_data["content"]["subheadline"],
            disclaimer=base_ad_data["content"]["disclaimer"],
            call_to_action=base_ad_data["content"]["call_to_action"],
            visual_description=base_ad_data["content"]["visual_description"],
            aspect_ratio=base_ad_data["content"]["aspect_ratio"]
        )
        
        base_ad = GeneratedAd(
            id=base_ad_data["id"],
            concept=concept,
            content=content,
            image_url=base_ad_data.get("image_url"),
            compliance_score=base_ad_data.get("compliance_score"),
            compliance_level=base_ad_data.get("compliance_level"),
            generated_at=datetime.fromisoformat(base_ad_data["generated_at"]) if base_ad_data.get("generated_at") else None
        )
        
        # Generate variations
        variations = await visual_ad_generation_service.regenerate_ad_variations(base_ad, variation_type)
        
        # Convert to serializable format
        serialized_variations = []
        for ad in variations:
            serialized_variations.append({
                "id": ad.id,
                "concept": {
                    "name": ad.concept.concept_name,
                    "description": ad.concept.description,
                    "visual_style": ad.concept.visual_style,
                    "emotional_trigger": ad.concept.emotional_trigger,
                    "target_audience": ad.concept.target_audience,
                    "inspiration": ad.concept.inspiration
                },
                "content": {
                    "headline": ad.content.headline,
                    "subheadline": ad.content.subheadline,
                    "disclaimer": ad.content.disclaimer,
                    "call_to_action": ad.content.call_to_action,
                    "visual_description": ad.content.visual_description,
                    "aspect_ratio": ad.content.aspect_ratio
                },
                "image_url": ad.image_url,
                "compliance_score": ad.compliance_score,
                "compliance_level": ad.compliance_level,
                "generated_at": ad.generated_at.isoformat() if ad.generated_at else None
            })
        
        return {
            "success": True,
            "variations": serialized_variations,
            "variation_type": variation_type,
            "total_variations": len(serialized_variations)
        }
        
    except Exception as e:
        logger.error(f"Error generating ad variations: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate ad variations: {str(e)}")

@router.get("/visual-ad-concepts")
async def get_visual_ad_concepts_endpoint():
    """Get available ad concept templates"""
    try:
        from services.visual_ad_generation_service import visual_ad_generation_service
        
        concepts = visual_ad_generation_service.concept_templates
        
        return {
            "success": True,
            "concepts": concepts
        }
        
    except Exception as e:
        logger.error(f"Error getting ad concepts: {e}")
        raise HTTPException(status_code=500, detail="Failed to get ad concepts")

# Generic Generate Request/Response Models
class GenerateRequest(BaseModel):
    campaign_description: str
    content_type: str  # 'headlines', 'ads', or 'ideas'
    context: Optional[Dict[str, Any]] = None

class GenerateResponse(BaseModel):
    success: bool
    generated_content: List[Any]
    compliance_results: Dict[str, Any]

@router.post("/generate", response_model=GenerateResponse)
async def generate_content(request: GenerateRequest):
    """Generic endpoint that routes to specific generation services based on content_type"""
    try:
        if request.content_type == "headlines":
            # Route to headlines endpoint
            headlines_request = HeadlinesRequest(
                campaign_description=request.campaign_description,
                context=request.context
            )
            result = await generate_headlines(headlines_request)
            return GenerateResponse(
                success=result.success,
                generated_content=result.headlines,
                compliance_results=result.compliance_results
            )
        
        elif request.content_type == "ads":
            # Route to social ads endpoint  
            ads_request = SocialAdsRequest(
                campaign_description=request.campaign_description,
                headlines=[],  # Empty for now, could be populated from context
                context=request.context
            )
            result = await generate_social_ads(ads_request)
            return GenerateResponse(
                success=result.success,
                generated_content=result.ads,
                compliance_results=result.compliance_results
            )
        
        elif request.content_type == "ideas":
            # Route to big ideas endpoint
            ideas_request = BigIdeasRequest(
                campaign_description=request.campaign_description,
                context=request.context
            )
            result = await generate_big_ideas(ideas_request)
            return GenerateResponse(
                success=result.success,
                generated_content=result.big_ideas,
                compliance_results=result.compliance_results
            )
        
        else:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid content_type: {request.content_type}. Must be 'headlines', 'ads', or 'ideas'"
            )
            
    except Exception as e:
        logger.error(f"Error in generate_content: {e}")
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")

