#!/usr/bin/env python3
"""
Test script to verify that compliance data is being returned by the API.
"""

import sys
import os
import asyncio
from pathlib import Path

# Add the backend src to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '.'))

from services.visual_ad_generation_service import VisualAdGenerationService
from loguru import logger


async def test_api_compliance_data():
    """Test that compliance data is properly included in the API response."""
    
    logger.info("🧪 Testing API compliance data...")
    
    try:
        service = VisualAdGenerationService()
        
        # Generate a single ad
        logger.info("📝 Generating WhatsApp/Telegram ad...")
        ads = await service.generate_enhanced_simple_rag_based_whatsap_telegram_ads(
            product_name="CFDs",
            referral_link="https://www.example.com",
            num_ads=1,
            image_aspect_ratio="1:1"
        )
        
        logger.info(f"✅ Generated {len(ads)} ads")
        
        # Check the first ad
        ad = ads[0]
        logger.info(f"\n📊 Ad Compliance Data:")
        logger.info(f"   Headline: {ad.headline}")
        logger.info(f"   Image ID: {ad.image_id}")
        logger.info(f"   Has compliance result: {ad.compliance_result is not None}")
        logger.info(f"   Has compliance error: {ad.compliance_error is not None}")
        
        if ad.compliance_result:
            compliance = ad.compliance_result
            logger.info(f"   Compliance Status: {compliance.status}")
            logger.info(f"   Category: {compliance.category}")
            logger.info(f"   Evidence: {compliance.evidence}")
            logger.info(f"   Severity: {compliance.severity}")
            if compliance.recommendation:
                logger.info(f"   Recommendation: {compliance.recommendation}")
        
        if ad.compliance_error:
            logger.warning(f"   Error: {ad.compliance_error}")
        
        # Test the API response conversion
        logger.info(f"\n🔄 Testing API response conversion...")
        
        # Convert compliance result to dict (same as in API)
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
        
        logger.info(f"   Converted compliance result: {compliance_result_dict is not None}")
        if compliance_result_dict:
            logger.info(f"   Status: {compliance_result_dict['status']}")
            logger.info(f"   Category: {compliance_result_dict['category']}")
            logger.info(f"   Evidence: {compliance_result_dict['evidence']}")
        
        logger.info("\n🎉 API compliance data test completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ API compliance data test failed: {e}")
        logger.exception("Full error details:")
        return False


if __name__ == "__main__":
    success = asyncio.run(test_api_compliance_data())
    sys.exit(0 if success else 1)
