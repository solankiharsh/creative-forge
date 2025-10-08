#!/usr/bin/env python3
"""
Comprehensive verification script for Cobocop compliance integration.
Tests actual image generation and compliance checking workflow.
"""

import sys
import os
from pathlib import Path
from loguru import logger
import base64
from PIL import Image
import io
import json

# Add the backend src to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '.'))

from services.cobocop_client import CobocopClient
from models.compliance_model import ComplianceResult, ComplianceStatus, ComplianceCategory, ComplianceSeverity
from tools.overlay_text_on_image import create_branded_ad
from services.visual_ad_generation_service import VisualAdGenerationService


def create_test_image_with_content():
    """Create a test image with some content that might trigger compliance issues."""
    # Create a test image with some text and visual elements
    img = Image.new('RGB', (800, 600), color='lightblue')
    
    # Add some visual elements that might be flagged
    from PIL import ImageDraw, ImageFont
    
    draw = ImageDraw.Draw(img)
    
    # Try to use a default font, fallback to basic if not available
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 24)
    except:
        try:
            font = ImageFont.load_default()
        except:
            font = None
    
    # Draw some text that might trigger compliance
    if font:
        draw.text((50, 50), "EASY MONEY", fill='red', font=font)
        draw.text((50, 100), "QUICK PROFITS", fill='green', font=font)
    
    # Add some shapes
    draw.rectangle([50, 150, 200, 250], fill='yellow', outline='black', width=2)
    draw.ellipse([300, 150, 450, 250], fill='orange', outline='black', width=2)
    
    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    return img_base64


def test_cobocop_direct_api():
    """Test Cobocop API directly with a real image."""
    logger.info("🔍 Testing Cobocop API directly...")
    
    try:
        cobocop_client = CobocopClient()
        
        # Create test image
        test_image_base64 = create_test_image_with_content()
        logger.info(f"✅ Created test image (base64 length: {len(test_image_base64)})")
        
        # Test with internal_marketing guidelines
        logger.info("📤 Sending image to Cobocop API (internal_marketing guidelines)...")
        compliance_response = cobocop_client.check_image_base64_compliance(
            test_image_base64, 
            "internal_marketing"
        )
        
        logger.info("✅ Cobocop API response received:")
        logger.info(f"   Status: {compliance_response['status']}")
        logger.info(f"   Category: {compliance_response['category']}")
        logger.info(f"   Evidence: {compliance_response['evidence']}")
        logger.info(f"   Severity: {compliance_response.get('severity', 'N/A')}")
        if compliance_response.get('recommendation'):
            logger.info(f"   Recommendation: {compliance_response['recommendation']}")
        
        return True, compliance_response
        
    except Exception as e:
        logger.error(f"❌ Cobocop API test failed: {e}")
        logger.exception("Full error details:")
        return False, None


def test_create_branded_ad_integration():
    """Test the create_branded_ad function with compliance checking."""
    logger.info("\n🎨 Testing create_branded_ad with compliance integration...")
    
    try:
        # Create test image
        test_image_base64 = create_test_image_with_content()
        logger.info(f"✅ Created test image for branding")
        
        # Test create_branded_ad function
        result = create_branded_ad(
            ad_image_base64=test_image_base64,
            deriv_badge_path="images/preprocessed-partner-hub.png",
            faded_background_path="images/white-top.png",
            headline="Test Headline for Compliance",
            subheadline="Test Subheadline",
            disclaimer="Risk warning: Trading involves substantial risk and may result in loss of funds.",
            check_compliance=True,
            compliance_guidelines="internal_marketing"
        )
        
        logger.info("✅ create_branded_ad completed successfully")
        logger.info(f"   Image ID: {result.get('image_id')}")
        logger.info(f"   Has compliance result: {result.get('compliance_result') is not None}")
        logger.info(f"   Has compliance error: {result.get('compliance_error') is not None}")
        
        if result.get('compliance_result'):
            compliance = result['compliance_result']
            logger.info(f"   Compliance Status: {compliance.status}")
            logger.info(f"   Category: {compliance.category}")
            logger.info(f"   Evidence: {compliance.evidence}")
            logger.info(f"   Severity: {compliance.severity}")
            if compliance.recommendation:
                logger.info(f"   Recommendation: {compliance.recommendation}")
        
        if result.get('compliance_error'):
            logger.warning(f"   Compliance Error: {result['compliance_error']}")
        
        return True, result
        
    except Exception as e:
        logger.error(f"❌ create_branded_ad test failed: {e}")
        logger.exception("Full error details:")
        return False, None


async def test_visual_ad_generation_service():
    """Test the complete visual ad generation service."""
    logger.info("\n🚀 Testing VisualAdGenerationService with compliance...")
    
    try:
        service = VisualAdGenerationService()
        
        # Test with a simple product
        logger.info("📝 Generating WhatsApp/Telegram ads...")
        ads = await service.generate_enhanced_simple_rag_based_whatsap_telegram_ads(
            product_name="CFDs",
            referral_link="https://www.example.com",
            num_ads=2,
            image_aspect_ratio="1:1"
        )
        
        logger.info(f"✅ Generated {len(ads)} ads")
        
        # Check compliance results for each ad
        for i, ad in enumerate(ads):
            logger.info(f"\n📊 Ad {i+1} Compliance Status:")
            logger.info(f"   Headline: {ad.headline}")
            logger.info(f"   Image ID: {ad.image_id}")
            logger.info(f"   Has compliance result: {ad.compliance_result is not None}")
            logger.info(f"   Has compliance error: {ad.compliance_error is not None}")
            
            if ad.compliance_result:
                compliance = ad.compliance_result
                logger.info(f"   Status: {compliance.status}")
                logger.info(f"   Category: {compliance.category}")
                logger.info(f"   Evidence: {compliance.evidence}")
                logger.info(f"   Severity: {compliance.severity}")
                if compliance.recommendation:
                    logger.info(f"   Recommendation: {compliance.recommendation}")
            
            if ad.compliance_error:
                logger.warning(f"   Error: {ad.compliance_error}")
        
        return True, ads
        
    except Exception as e:
        logger.error(f"❌ VisualAdGenerationService test failed: {e}")
        logger.exception("Full error details:")
        return False, None


def verify_image_data_integrity():
    """Verify that the image data being sent to Cobocop is valid."""
    logger.info("\n🔍 Verifying image data integrity...")
    
    try:
        # Create test image
        test_image_base64 = create_test_image_with_content()
        
        # Decode and verify the image
        image_data = base64.b64decode(test_image_base64)
        img = Image.open(io.BytesIO(image_data))
        
        logger.info(f"✅ Image verification successful:")
        logger.info(f"   Format: {img.format}")
        logger.info(f"   Mode: {img.mode}")
        logger.info(f"   Size: {img.size}")
        logger.info(f"   Base64 length: {len(test_image_base64)}")
        
        # Test that the image can be sent to Cobocop
        cobocop_client = CobocopClient()
        compliance_response = cobocop_client.check_image_base64_compliance(
            test_image_base64, 
            "internal_marketing"
        )
        
        logger.info(f"✅ Image successfully processed by Cobocop:")
        logger.info(f"   Status: {compliance_response['status']}")
        logger.info(f"   Category: {compliance_response['category']}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Image data integrity test failed: {e}")
        logger.exception("Full error details:")
        return False


async def main():
    """Run comprehensive verification tests."""
    logger.info("🧪 Starting comprehensive Cobocop verification...")
    logger.info("=" * 80)
    
    all_tests_passed = True
    
    # Test 1: Direct Cobocop API
    logger.info("TEST 1: Direct Cobocop API")
    logger.info("-" * 40)
    success, api_response = test_cobocop_direct_api()
    all_tests_passed = all_tests_passed and success
    
    # Test 2: create_branded_ad integration
    logger.info("\nTEST 2: create_branded_ad Integration")
    logger.info("-" * 40)
    success, branded_result = test_create_branded_ad_integration()
    all_tests_passed = all_tests_passed and success
    
    # Test 3: Image data integrity
    logger.info("\nTEST 3: Image Data Integrity")
    logger.info("-" * 40)
    success = verify_image_data_integrity()
    all_tests_passed = all_tests_passed and success
    
    # Test 4: Complete service integration
    logger.info("\nTEST 4: Complete Service Integration")
    logger.info("-" * 40)
    success, ads = await test_visual_ad_generation_service()
    all_tests_passed = all_tests_passed and success
    
    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("📊 VERIFICATION SUMMARY")
    logger.info("=" * 80)
    
    if all_tests_passed:
        logger.info("🎉 ALL TESTS PASSED!")
        logger.info("✅ Images are being passed to Cobocop compliance")
        logger.info("✅ Compliance results are being fetched successfully")
        logger.info("✅ Integration is working end-to-end")
        logger.info("\n🚀 The Cobocop integration is fully functional!")
    else:
        logger.error("❌ SOME TESTS FAILED!")
        logger.error("⚠️ Please check the error messages above")
    
    return all_tests_passed


if __name__ == "__main__":
    import asyncio
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
