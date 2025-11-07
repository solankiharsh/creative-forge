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
from enum import Enum
from pathlib import Path
import uuid
from datetime import datetime


from services.claude_service import claude_service
from services.compliance_service import compliance_service
from services.document_service import document_service
from tools.intelligent_headline_tool import enhanced_intelligent_headline_tool
from services.supabase_logging_service import supabase_logging_service, BotLogData
from services.config_service import config_service
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

def _validate_api_keys_for_ad_generation():
    """
    Validate that required API keys are configured for ad generation.
    
    OpenAI and Google keys can be provided via:
    1. Environment variables (OPENAI_API_KEY, GOOGLE_API_KEY) - Preferred for production
    2. Config file (config.toml) - Set via Settings UI
    
    Config file values override environment variables if both are present.
    """
    missing_keys = []
    
    # Check OpenAI API key (needed for text generation)
    openai_config = config_service.app_config.get('openai', {})
    openai_api_key = openai_config.get('api_key')
    
    if not openai_api_key:
        missing_keys.append("OpenAI")
    
    # Check Google API key (needed for image generation)
    google_config = config_service.app_config.get('google', {})
    google_api_key = google_config.get('api_key')
    
    if not google_api_key:
        missing_keys.append("Google")
    
    # Log validation results (without emojis)
    logger.info("API Key validation for ad generation:")
    logger.info(f"  OpenAI API key: {'Found' if openai_api_key else 'Missing'}")
    logger.info(f"  Google API key: {'Found' if google_api_key else 'Missing'}")
    
    if missing_keys:
        missing_keys_str = " and ".join(missing_keys)
        logger.error(f"Missing API keys: {missing_keys_str}")
        
        error_message = (
            f"Missing required API keys: {missing_keys_str}. "
            f"Please add these keys to your environment variables "
            f"(OPENAI_API_KEY, GOOGLE_API_KEY) or go to Settings (top right) "
            f"and configure them manually, then save."
        )
        
        raise HTTPException(
            status_code=400,
            detail=error_message
        )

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

class Whatsapp_Telegram_AdsRequest(BaseModel):
    product_name: str
    referral_url: Optional[str] = None

class WhatsAppTelegramAdResponse(BaseModel):
    headline: str
    subHeadline: str
    copy: str
    image_url: str
    visual_description: str
    image_id: Optional[str] = None
    compliance_result: Optional[Dict[str, Any]] = None
    compliance_error: Optional[str] = None 
    visual_benefit_integration: str
    visual_method: str
    visual_instant_understanding: str
    copy_text_psychological_elements_used: str
    session_id: Optional[str] = None  # For persistence like canvas sessions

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
        # Validate required API keys
        _validate_api_keys_for_ad_generation()
        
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
        
    except HTTPException as he:
        # Re-raise HTTP exceptions (like API key validation errors) as-is
        raise he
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
    """Generate complete visual ads with sophisticated image concepts using master.py methodology"""
    try:
        from services.visual_ad_generation_service import visual_ad_generation_service

        # Extract parameters with enhanced defaults
        document_content = request.campaign_description
        optional_text = request.context.get("optional_text", "") if request.context else ""
        target_audience = request.context.get("target_audience", "beginner_traders") if request.context else "beginner_traders"
        num_ads = min(request.context.get("num_ads", 10) if request.context else 10, 10)  # Limit to 10

        logger.info(f"Generating {num_ads} visual ads using sophisticated master.py methodology")

        # Generate visual ads using the enhanced service with sophisticated prompts
        ads = await visual_ad_generation_service.generate_visual_ads(
            document_content=document_content,
            optional_text=optional_text,
            target_audience=target_audience,
            num_ads=num_ads
        )

        # Convert to serializable format matching VisualAdGenerator.tsx interface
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
                "generated_at": ad.generated_at.isoformat() if ad.generated_at else None,
                # Add metadata for debugging
                "whipple_method_used": ad.content.visual_description.split('.')[0] if ad.content.visual_description else "unknown",
                "has_coral_accent": "coral" in (ad.content.visual_description or "").lower()
            })

        logger.info(f"Successfully generated {len(serialized_ads)} visual ads")

        return {
            "success": True,
            "ads": serialized_ads,
            "total_generated": len(serialized_ads),
            "methodology": "sophisticated_master_py_prompts",
            "whipple_methods_available": ["Metaphorical", "Conceptual", "Opposite", "Absolute", "Absurdist"]
        }

    except Exception as e:
        logger.error(f"Error generating visual ads: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate visual ads: {str(e)}")



@router.post("/generate-ads-enhanced", response_model=List[WhatsAppTelegramAdResponse])
async def generate_ads_enhanced_endpoint(request: Dict[str, Any]):
    """
    Enhanced premium ad generation using Big Ideas Generator and Advanced Headline Generator.
    
    Workflow:
    1. Retrieve product document
    2. **BIG IDEAS GENERATION**: Generate Apple/Nike caliber concepts with psychological triggers
    3. **ADVANCED HEADLINES**: Use Tree of Thoughts methodology for sophisticated headlines  
    4. **COORDINATED STRATEGY**: Align all elements with big idea's psychological triggers and voices
    5. **PREMIUM VISUALS**: Generate images aligned with big idea visual concepts
    6. **REFINED COPY**: Create compelling copy that maintains big idea emotional impact
    """
    
    try:
        # Add comprehensive logging for debugging
        logger.info(f"🔍 generate-ads-enhanced endpoint called")
        logger.info(f"📥 Request data: {request}")
        logger.info(f"📊 Request type: {type(request)}")
        
        # Validate required API keys
        _validate_api_keys_for_ad_generation()
        
        from services.visual_ad_generation_service import visual_ad_generation_service
        
        # Extract parameters with defaults
        product_name = request.get("product_name")
        referral_link = request.get("referral_url", "")  # Fix: frontend sends referral_url
        num_ads = request.get("num_ads", 3)
        image_aspect_ratio = request.get("image_aspect_ratio", "16:9")
        
        logger.info(f"📋 Extracted parameters:")
        logger.info(f"   • product_name: {product_name}")
        logger.info(f"   • referral_link: {referral_link}")
        logger.info(f"   • num_ads: {num_ads} (type: {type(num_ads)})")
        logger.info(f"   • image_aspect_ratio: {image_aspect_ratio}")
        
        if not product_name:
            logger.error(f"❌ Validation failed: product_name is required")
            raise HTTPException(status_code=400, detail="product_name is required")
        
        # Validate parameters
        valid_aspect_ratios = ["1:1", "4:3", "3:4", "16:9", "9:16"]
            
        if image_aspect_ratio not in valid_aspect_ratios:
            logger.error(f"❌ Validation failed: Invalid image_aspect_ratio '{image_aspect_ratio}'. Valid options: {valid_aspect_ratios}")
            raise HTTPException(status_code=400, detail=f"Invalid image_aspect_ratio. Must be one of: {valid_aspect_ratios}")
            
        if not isinstance(num_ads, int) or num_ads < 1 or num_ads > 9:
            logger.error(f"❌ Validation failed: Invalid num_ads '{num_ads}' (type: {type(num_ads)}). Must be integer between 1 and 9")
            raise HTTPException(status_code=400, detail="num_ads must be an integer between 1 and 9")
        
        logger.info(f"✅ All validations passed, proceeding with ad generation")
        
        # Generate enhanced premium ads
        whatsapp_telegram_ads = await visual_ad_generation_service.generate_enhanced_simple_rag_based_whatsapp_telegram_ads(
            product_name=product_name,
            referral_link=referral_link,
            num_ads=num_ads,
            image_aspect_ratio=image_aspect_ratio
        )

        # Convert dataclass objects to Pydantic response models
        response_ads = []
        for ad in whatsapp_telegram_ads:
            # Convert compliance result to dict if it exists
            compliance_result_dict = None
            if ad.compliance_result:
                compliance_result_dict = {
                    "status": ad.compliance_result.status.value if hasattr(ad.compliance_result.status, 'value') else str(ad.compliance_result.status),
                    "category": ad.compliance_result.category.value if hasattr(ad.compliance_result.category, 'value') else str(ad.compliance_result.category),
                    "evidence": ad.compliance_result.evidence,
                    "severity": ad.compliance_result.severity.value if hasattr(ad.compliance_result.severity, 'value') else str(ad.compliance_result.severity),
                    "recommendation": ad.compliance_result.recommendation,
                    "guidelines": ad.compliance_result.guidelines,
                    "checked_at": ad.compliance_result.checked_at
                }
            
            response_ads.append(WhatsAppTelegramAdResponse(
                headline=ad.headline,
                subHeadline=ad.subHeadline,
                copy=ad.copy,
                copy_text_psychological_elements_used=ad.copy_text_psychological_elements_used,
                image_url=ad.display_img_url,
                visual_description=ad.visual_description,
                image_id=ad.image_id,
                compliance_result=compliance_result_dict,
                compliance_error=ad.compliance_error,
                visual_benefit_integration=ad.visual_benefit_integration,
                visual_method=ad.visual_method,
                visual_instant_understanding=ad.visual_instant_understanding,
            ))

        # Save to database for persistence (like canvas sessions)
        from services.db_service import db_service
        import uuid
        
        # Generate session ID for this ad generation
        session_id = str(uuid.uuid4())
        
        # Save ad session with all ads - properly serialize compliance results
        ads_for_session = []
        for ad in whatsapp_telegram_ads:
            ad_dict = ad.__dict__.copy()
            
            # Properly serialize compliance_result if it exists
            if ad.compliance_result:
                ad_dict["compliance_result"] = {
                    "status": ad.compliance_result.status.value if hasattr(ad.compliance_result.status, 'value') else str(ad.compliance_result.status),
                    "category": ad.compliance_result.category.value if hasattr(ad.compliance_result.category, 'value') else str(ad.compliance_result.category),
                    "evidence": ad.compliance_result.evidence,
                    "severity": ad.compliance_result.severity.value if hasattr(ad.compliance_result.severity, 'value') else str(ad.compliance_result.severity),
                    "recommendation": ad.compliance_result.recommendation,
                    "guidelines": ad.compliance_result.guidelines,
                    "checked_at": ad.compliance_result.checked_at
                }
            
            ads_for_session.append(ad_dict)
        
        session_data = {
            "product_name": product_name,
            "referral_url": referral_link,
            "num_ads": num_ads,
            "image_aspect_ratio": image_aspect_ratio,
            "ads": ads_for_session,
            "generated_at": datetime.now().isoformat()
        }
        
        await db_service.save_ad_session(
            session_id=session_id,
            product_name=product_name,
            ads_data=json.dumps(session_data),
            session_name=f"ConversaAds - {product_name}"
        )
        
        # Save individual ads with compliance data
        for i, ad in enumerate(whatsapp_telegram_ads):
            ad_id = f"{session_id}_ad_{i+1}"
            compliance_json = None
            
            if ad.compliance_result:
                compliance_json = json.dumps({
                    "status": ad.compliance_result.status.value if hasattr(ad.compliance_result.status, 'value') else str(ad.compliance_result.status),
                    "category": ad.compliance_result.category.value if hasattr(ad.compliance_result.category, 'value') else str(ad.compliance_result.category),
                    "evidence": ad.compliance_result.evidence,
                    "severity": ad.compliance_result.severity.value if hasattr(ad.compliance_result.severity, 'value') else str(ad.compliance_result.severity),
                    "recommendation": ad.compliance_result.recommendation,
                    "guidelines": ad.compliance_result.guidelines,
                    "checked_at": ad.compliance_result.checked_at
                })
            
            await db_service.save_ad_with_compliance(
                ad_id=ad_id,
                session_id=session_id,
                ad_data=json.dumps(ad.__dict__, default=str),
                compliance_data=compliance_json
            )
        
        # Add session_id to response for frontend to use for persistence
        for ad_response in response_ads:
            ad_response.session_id = session_id
        
        logger.info(f"✅ Saved ad session {session_id} with {len(response_ads)} ads to database")
        
        return response_ads
        
    except HTTPException as he:
        # Re-raise HTTP exceptions (like validation errors)
        logger.error(f"❌ HTTP Exception in generate-ads-enhanced: {he.detail}")
        raise he
    except Exception as e:
        logger.error(f"❌ Unexpected error in generate-ads-enhanced: {str(e)}")
        logger.exception("Full exception details:")
        raise HTTPException(status_code=500, detail=f"Failed to generate enhanced ads: {str(e)}")

# Ad Session Persistence Endpoints (similar to canvas)

@router.get("/sessions")
async def list_ad_sessions(limit: int = 50):
    """List recent ad generation sessions"""
    try:
        from services.db_service import db_service
        sessions = await db_service.list_ad_sessions(limit=limit)
        return {"success": True, "sessions": sessions}
    except Exception as e:
        logger.error(f"Error listing ad sessions: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list ad sessions: {str(e)}")

@router.get("/sessions/{session_id}")
async def get_ad_session(session_id: str):
    """Retrieve a specific ad session with all generated ads"""
    try:
        from services.db_service import db_service
        session = await db_service.get_ad_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Ad session not found")
        
        # Get compliance summary for this session
        compliance_summary = await db_service.get_session_compliance_summary(session_id)
        session["compliance_summary"] = compliance_summary
        
        return {"success": True, "session": session}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving ad session {session_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve ad session: {str(e)}")

@router.get("/compliance/analytics")
async def get_compliance_analytics(session_id: Optional[str] = None, days: int = 30):
    """Get intelligent compliance analytics and insights"""
    try:
        from services.db_service import db_service
        analytics = await db_service.get_compliance_analytics(session_id=session_id, days=days)
        return {"success": True, "analytics": analytics}
    except Exception as e:
        logger.error(f"Error getting compliance analytics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get compliance analytics: {str(e)}")

@router.get("/compliance/summary/{session_id}")
async def get_session_compliance_summary(session_id: str):
    """Get compliance summary for a specific ad session"""
    try:
        from services.db_service import db_service
        summary = await db_service.get_session_compliance_summary(session_id)
        return {"success": True, "summary": summary}
    except Exception as e:
        logger.error(f"Error getting compliance summary for session {session_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get compliance summary: {str(e)}")

@router.post("/regenerate-ad-variations")
async def regenerate_ad_variations_endpoint(request: Dict[str, Any]):
    """Generate variations of an existing ad using sophisticated methodology"""
    try:
        from services.visual_ad_generation_service import visual_ad_generation_service

        # Extract parameters
        base_ad_data = request.get("base_ad")
        variation_type = request.get("variation_type", "headlines")  # "headlines" or "concepts"

        if not base_ad_data:
            raise ValueError("base_ad is required")

        logger.info(f"Regenerating ad variations of type '{variation_type}' using sophisticated methodology")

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

        # Generate variations using the enhanced service
        variations = await visual_ad_generation_service.regenerate_ad_variations(base_ad, variation_type)

        # Convert to serializable format with enhanced metadata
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
                "generated_at": ad.generated_at.isoformat() if ad.generated_at else None,
                # Add debug metadata
                "variation_source": "sophisticated_regeneration",
                "whipple_method_used": ad.content.visual_description.split('.')[0] if ad.content.visual_description else "unknown"
            })

        logger.info(f"Successfully generated {len(serialized_variations)} ad variations")

        return {
            "success": True,
            "variations": serialized_variations,
            "variation_type": variation_type,
            "total_variations": len(serialized_variations),
            "methodology": "sophisticated_master_py_prompts",
            "base_ad_concept": base_ad.concept.concept_name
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

# Advanced Generation Endpoints

@router.get("/advanced/options")
async def get_advanced_generation_options():
    """Get available options for advanced generation"""
    try:
        return {
            "success": True,
            "options": {
                "primary_objectives": {
                    "brand_awareness": {
                        "name": "Brand Awareness",
                        "description": "Focus on visibility and recognition",
                        "best_for": "Building market presence and recognition"
                    },
                    "lead_generation": {
                        "name": "Lead Generation",
                        "description": "Capture potential customers",
                        "best_for": "Converting prospects into leads"
                    },
                    "drive_sales": {
                        "name": "Drive Sales",
                        "description": "Convert prospects to customers",
                        "best_for": "Direct sales and conversions"
                    },
                    "customer_retention": {
                        "name": "Customer Retention",
                        "description": "Keep existing customers engaged",
                        "best_for": "Loyalty and repeat engagement"
                    },
                    "engagement": {
                        "name": "Engagement",
                        "description": "Build community and interactions",
                        "best_for": "Social media engagement and community building"
                    }
                },
                "brand_tones": {
                    "professional": {
                        "name": "Professional",
                        "description": "Clean, reliable business communication",
                        "best_for": "Corporate and B2B audiences"
                    },
                    "casual_friendly": {
                        "name": "Casual & Friendly",
                        "description": "Approachable, warm communication",
                        "best_for": "Consumer audiences and community building"
                    },
                    "urgent_action": {
                        "name": "Urgent & Action-Oriented",
                        "description": "Direct, compelling calls to action",
                        "best_for": "Time-sensitive campaigns and sales"
                    },
                    "expert_authoritative": {
                        "name": "Expert & Authoritative",
                        "description": "Data-driven expertise with authority",
                        "best_for": "Educational content and thought leadership"
                    }
                },
                "target_audiences": {
                    "beginner_traders": "New to trading, need education and support",
                    "experienced_traders": "Have trading experience, want advanced tools",
                    "professional_traders": "Full-time traders, need institutional-level tools",
                    "retail_investors": "Long-term investors, focus on diversification",
                    "young_professionals": "Tech-savvy, mobile-first generation",
                    "high_net_worth": "Wealthy individuals, premium service focus"
                },
                "big_idea_frameworks": {
                    "transformation": "Focus on personal/professional transformation",
                    "rebellion": "Challenge status quo and traditional ways",
                    "community": "Building communities and belonging",
                    "innovation": "Leading with cutting-edge solutions",
                    "empowerment": "Giving power and control to individuals"
                }
            }
        }
    except Exception as e:
        logger.error(f"Error getting advanced options: {e}")
        raise HTTPException(status_code=500, detail="Failed to get advanced options")

@router.post("/advanced/headlines")
async def generate_advanced_headlines(request: Dict[str, Any]):
    """Generate headlines using advanced Tree of Thoughts methodology"""
    try:
        from tools.advanced_headline_generator import advanced_headline_generator_func

        campaign_description = request.get("campaign_description", "")
        if not campaign_description:
            raise HTTPException(status_code=400, detail="campaign_description is required")

        primary_objective = request.get("primary_objective", "lead_generation")
        brand_tone = request.get("brand_tone", "professional")
        use_tree_of_thoughts = request.get("use_tree_of_thoughts", True)

        result = advanced_headline_generator_func(
            campaign_description=campaign_description,
            primary_objective=primary_objective,
            brand_tone=brand_tone,
            use_tree_of_thoughts=use_tree_of_thoughts
        )

        return result

    except Exception as e:
        logger.error(f"Error generating advanced headlines: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate advanced headlines: {str(e)}")

@router.post("/advanced/visual-concepts")
async def generate_advanced_visual_concepts(request: Dict[str, Any]):
    """Generate visual concepts for headlines using Whipple methodology"""
    try:
        from tools.visual_ad_generator import batch_visual_ad_generator_func

        headlines = request.get("headlines", [])
        if not headlines:
            raise HTTPException(status_code=400, detail="headlines array is required")

        campaign_context = request.get("campaign_context", "")
        target_audience = request.get("target_audience", "traders")
        brand_tone = request.get("brand_tone", "professional")

        result = batch_visual_ad_generator_func(
            headlines=headlines,
            campaign_context=campaign_context,
            target_audience=target_audience,
            brand_tone=brand_tone
        )

        return result

    except Exception as e:
        logger.error(f"Error generating visual concepts: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate visual concepts: {str(e)}")

@router.post("/advanced/big-ideas")
async def generate_advanced_big_ideas(request: Dict[str, Any]):
    """Generate big ideas using Apple/Nike style frameworks"""
    try:
        from tools.big_ideas_generator import big_ideas_generator_func, campaign_theme_generator_func

        campaign_description = request.get("campaign_description", "")
        if not campaign_description:
            raise HTTPException(status_code=400, detail="campaign_description is required")

        target_audience = request.get("target_audience", "traders")
        brand_tone = request.get("brand_tone", "professional")
        primary_objective = request.get("primary_objective", "drive_sales")
        synthesis_approach = request.get("synthesis_approach", "3-layer")
        num_ideas = min(request.get("num_ideas", 5), 10)  # Max 10

        result = big_ideas_generator_func(
            campaign_description=campaign_description,
            target_audience=target_audience,
            brand_tone=brand_tone,
            primary_objective=primary_objective,
            num_ideas=num_ideas,
            synthesis_approach=synthesis_approach
        )

        return result

    except Exception as e:
        logger.error(f"Error generating big ideas: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate big ideas: {str(e)}")

@router.post("/advanced/big-ideas-with-research")
async def generate_big_ideas_with_research(request: Dict[str, Any]):
    """
    Generate big ideas with optional web research using PraisonAI
    
    This endpoint enhances the standard big ideas generator with real-time web research
    to provide market insights, trends, and competitive intelligence.
    
    Request body:
    - campaign_description (required): Campaign description or brief
    - target_audience (optional, default: "traders"): Target audience description
    - brand_tone (optional, default: "professional"): Brand tone
    - primary_objective (optional, default: "drive_sales"): Primary objective
    - num_ideas (optional, default: 5): Number of ideas to generate (max 10)
    - synthesis_approach (optional, default: "3-layer"): Synthesis approach
    - enable_research (optional, default: true): Whether to enable web research
    - research_depth (optional, default: "standard"): Research depth - "light", "standard", or "deep"
    """
    try:
        from tools.enhanced_big_ideas_generator import enhanced_big_ideas_generator_impl

        campaign_description = request.get("campaign_description", "")
        if not campaign_description:
            raise HTTPException(status_code=400, detail="campaign_description is required")

        target_audience = request.get("target_audience", "traders")
        brand_tone = request.get("brand_tone", "professional")
        primary_objective = request.get("primary_objective", "drive_sales")
        synthesis_approach = request.get("synthesis_approach", "3-layer")
        num_ideas = min(request.get("num_ideas", 5), 10)  # Max 10
        enable_research = request.get("enable_research", True)
        research_depth = request.get("research_depth", "standard")
        
        # Validate research_depth
        if research_depth not in ["light", "standard", "deep"]:
            research_depth = "standard"
            logger.warning(f"Invalid research_depth '{request.get('research_depth')}', using 'standard'")

        logger.info(f"Generating big ideas with research: enable_research={enable_research}, depth={research_depth}")

        result = await enhanced_big_ideas_generator_impl(
            campaign_description=campaign_description,
            target_audience=target_audience,
            brand_tone=brand_tone,
            primary_objective=primary_objective,
            num_ideas=num_ideas,
            synthesis_approach=synthesis_approach,
            enable_research=enable_research,
            research_depth=research_depth
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating big ideas with research: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate big ideas: {str(e)}")

@router.post("/advanced/campaign-themes")
async def generate_campaign_themes(request: Dict[str, Any]):
    """Generate overarching campaign themes"""
    try:
        from tools.big_ideas_generator import campaign_theme_generator_func

        core_message = request.get("core_message", "")
        if not core_message:
            raise HTTPException(status_code=400, detail="core_message is required")

        target_audience = request.get("target_audience", "traders")
        campaign_goals = request.get("campaign_goals", ["awareness", "acquisition"])
        brand_values = request.get("brand_values", ["innovation", "transparency", "education"])

        result = campaign_theme_generator_func(
            core_message=core_message,
            target_audience=target_audience,
            campaign_goals=campaign_goals,
            brand_values=brand_values
        )

        return result

    except Exception as e:
        logger.error(f"Error generating campaign themes: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate campaign themes: {str(e)}")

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
    """Generic endpoint that routes to specific generation services with enhanced parameters"""
    try:
        # Enhanced context with parameters for our sophisticated tools
        enhanced_context = request.context.copy() if request.context else {}

        # Add default parameters for our advanced tools
        if "primary_objective" not in enhanced_context:
            enhanced_context["primary_objective"] = "lead_generation"
        if "brand_tone" not in enhanced_context:
            enhanced_context["brand_tone"] = "professional"
        if "target_audience" not in enhanced_context:
            enhanced_context["target_audience"] = "traders"
        if "use_tree_of_thoughts" not in enhanced_context:
            enhanced_context["use_tree_of_thoughts"] = True

        logger.info(f"Enhanced context for {request.content_type}: {enhanced_context}")

        if request.content_type == "headlines":
            # Route to headlines endpoint with enhanced context
            headlines_request = HeadlinesRequest(
                campaign_description=request.campaign_description,
                context=enhanced_context
            )
            result = await generate_headlines(headlines_request)
            return GenerateResponse(
                success=result.success,
                generated_content=result.headlines,
                compliance_results=result.compliance_results
            )

        elif request.content_type == "ads":
            # Route to social ads endpoint with enhanced context
            ads_request = SocialAdsRequest(
                campaign_description=request.campaign_description,
                headlines=[],  # Will be generated by our tool if empty
                context=enhanced_context
            )
            result = await generate_social_ads(ads_request)
            return GenerateResponse(
                success=result.success,
                generated_content=result.ads,
                compliance_results=result.compliance_results
            )

        elif request.content_type == "ideas":
            # Route to big ideas endpoint with enhanced context
            ideas_request = BigIdeasRequest(
                campaign_description=request.campaign_description,
                context=enhanced_context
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

