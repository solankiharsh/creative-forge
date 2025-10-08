"""
Compliance Enhancement Templates
Provides templates for regenerating content based on compliance feedback.
"""

from typing import Dict, Any, List
from loguru import logger


def create_compliance_aware_headline_prompt(original_headline: str, compliance_feedback: Dict[str, str]) -> str:
    """
    Create a compliant headline using Gemini 2.5 Flash Image Preview.
    Maintains psychological impact while fixing compliance issues.
    """
    evidence = compliance_feedback.get("evidence", "")
    recommendation = compliance_feedback.get("recommendation", "")
    
    logger.info(f"🤖 Enhancing headline for compliance")
    logger.info(f"📝 Original: {original_headline}")
    logger.info(f"🔍 Evidence: {evidence}")
    
    template_prompt = f"""
ORIGINAL HEADLINE: {original_headline}

COMPLIANCE ISSUES TO FIX:
- AVOID: {evidence}
- APPLY: {recommendation}

REQUIREMENTS:
- Keep the same psychological impact and benefit
- Use compliance-safe language
- Focus on education and responsible trading
- Avoid guarantees, promises, or risk-free claims

Create a compliant version that maintains the original intent but fixes compliance issues.

Output only the new compliant headline.
"""
    
    try:
        # Check if we're in the right environment
        try:
            import google.generativeai as genai
        except ImportError as e:
            logger.error(f"❌ CRITICAL: google.generativeai not available in current Python environment")
            logger.error(f"❌ SOLUTION: Server must be started with 'poetry run python main.py'")
            raise Exception(f"google.generativeai not available. Server must run in Poetry environment. Use: poetry run python main.py")
        
        import os
        
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise Exception("GOOGLE_API_KEY environment variable not set")
        
        logger.info(f"🔧 Using Gemini 2.5 Flash Image Preview for headline enhancement")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash-image-preview")
        
        logger.info(f"📤 Sending prompt to Gemini: {template_prompt[:200]}...")
        response = model.generate_content(template_prompt)
        logger.info(f"📥 Received response from Gemini")
        
        if hasattr(response, 'text') and response.text:
            enhanced_headline = response.text.strip()
            logger.info(f"✅ Generated compliant headline: {enhanced_headline}")
            return enhanced_headline
        else:
            logger.warning("⚠️ Gemini returned empty response, using fallback")
            return original_headline
            
    except Exception as e:
        logger.error(f"❌ Error enhancing headline: {e}")
        return original_headline


def create_compliance_aware_subheadline_prompt(original_subheadline: str, compliance_feedback: Dict[str, str]) -> str:
    """
    Create a compliant subheadline using Gemini 2.5 Flash Image Preview.
    """
    evidence = compliance_feedback.get("evidence", "")
    recommendation = compliance_feedback.get("recommendation", "")
    
    logger.info(f"🤖 Enhancing subheadline for compliance")
    logger.info(f"📝 Original: {original_subheadline}")
    
    template_prompt = f"""
ORIGINAL SUBHEADLINE: {original_subheadline}

COMPLIANCE ISSUES TO FIX:
- AVOID: {evidence}
- APPLY: {recommendation}

REQUIREMENTS:
- Use compliance-safe language
- Focus on education and skill building
- Avoid guarantees or unrealistic promises

Create a compliant version that maintains the original intent.

Output only the new compliant subheadline.
"""
    
    try:
        # Check if we're in the right environment
        try:
            import google.generativeai as genai
        except ImportError as e:
            logger.error(f"❌ CRITICAL: google.generativeai not available in current Python environment")
            logger.error(f"❌ SOLUTION: Server must be started with 'poetry run python main.py'")
            raise Exception(f"google.generativeai not available. Server must run in Poetry environment. Use: poetry run python main.py")
        
        import os
        
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise Exception("GOOGLE_API_KEY environment variable not set")
        
        logger.info(f"🔧 Using Gemini 2.5 Flash Image Preview for subheadline enhancement")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash-image-preview")
        
        logger.info(f"📤 Sending prompt to Gemini: {template_prompt[:200]}...")
        response = model.generate_content(template_prompt)
        logger.info(f"📥 Received response from Gemini")
        
        if hasattr(response, 'text') and response.text:
            enhanced_subheadline = response.text.strip()
            logger.info(f"✅ Generated compliant subheadline: {enhanced_subheadline}")
            return enhanced_subheadline
        else:
            return original_subheadline
            
    except Exception as e:
        logger.error(f"❌ Error enhancing subheadline: {e}")
        return original_subheadline


def create_compliance_aware_image_prompt(original_description: str, compliance_feedback: Dict[str, str]) -> str:
    """
    Create a compliant image description using Gemini 2.5 Flash Image Preview.
    """
    evidence = compliance_feedback.get("evidence", "")
    recommendation = compliance_feedback.get("recommendation", "")
    
    logger.info(f"🤖 Enhancing image description for compliance")
    logger.info(f"📝 Original: {original_description[:200]}...")
    
    template_prompt = f"""
CORE CONCEPT: {original_description}

APPLY COMPLIANCE FIXES:
- AVOID: {evidence}
- RECOMMENDATIONS: {recommendation}

Create a compliant version of the core concept by removing problematic elements and applying the recommendations. Keep the same scene/setting but make it professional and appropriate.

Output only the new compliant image description.
"""
    
    try:
        # Check if we're in the right environment
        try:
            import google.generativeai as genai
        except ImportError as e:
            logger.error(f"❌ CRITICAL: google.generativeai not available in current Python environment")
            logger.error(f"❌ SOLUTION: Server must be started with 'poetry run python main.py'")
            raise Exception(f"google.generativeai not available. Server must run in Poetry environment. Use: poetry run python main.py")
        
        import os
        
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise Exception("GOOGLE_API_KEY environment variable not set")
        
        logger.info(f"🔧 Using Gemini 2.5 Flash Image Preview for image description enhancement")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash-image-preview")
        
        logger.info(f"📤 Sending prompt to Gemini: {template_prompt[:200]}...")
        response = model.generate_content(template_prompt)
        logger.info(f"📥 Received response from Gemini")
        
        if hasattr(response, 'text') and response.text:
            enhanced_prompt = response.text.strip()
            
            logger.info(f"📥 NANO BANANA (Gemini) OUTPUT:")
            logger.info(f"   Full response: {enhanced_prompt}")
            logger.info(f"   Response length: {len(enhanced_prompt)} characters")
            
            # Apply the same constraints as normal flow
            REAL_CONSTRAINTS = "Photorealistic, natural lighting. No text, letters, numbers, logos, symbols anywhere. Avoid CGI, cartoon, illustration, anime. Scene must be logical and realistic."
            final_prompt = f"{enhanced_prompt}. {REAL_CONSTRAINTS}"
            
            logger.info(f"✅ Generated compliant image description: {enhanced_prompt[:200]}...")
            logger.info(f"🎯 Final prompt with constraints: {final_prompt[:200]}...")
            return final_prompt
        else:
            logger.warning("⚠️ Gemini returned empty response, using fallback")
            return original_description
            
    except Exception as e:
        logger.error(f"❌ Error enhancing image description: {e}")
        return original_description


def create_compliance_enhanced_headline_generation_prompt(
    original_headline: str, 
    compliance_feedback: Dict[str, str],
    product_name: str,
    extracted_params: Dict[str, Any],
    platform_context: List[Dict[str, Any]]
) -> str:
    """
    Create a compliant headline using Gemini 2.5 Flash Image Preview.
    This approach uses ONLY Gemini for headline regeneration - no other models.
    """
    evidence = compliance_feedback.get("evidence", "")
    recommendation = compliance_feedback.get("recommendation", "")
    
    logger.info(f"🔧 Using Gemini 2.5 Flash Image Preview for headline regeneration")
    logger.info(f"📝 Original headline: {original_headline}")
    logger.info(f"🔍 Evidence: {evidence}")
    logger.info(f"💡 Recommendation: {recommendation}")
    
    # Create enhanced prompt template for Gemini
    enhancement_prompt = f"""
ORIGINAL HEADLINE: {original_headline}
PRODUCT: {product_name}

COMPLIANCE ISSUES TO AVOID:
- {evidence}

COMPLIANCE REQUIREMENTS TO APPLY:
- {recommendation}

TASK: Create a compliant headline that follows the existing headline generation flow and style.

The compliant headline should:
1. Follow the same psychological impact and emotional appeal as the original headline generation prompts
2. Focus on education and responsible trading
3. Avoid guarantees, promises, or risk-free claims
4. Include risk awareness
5. Be engaging but compliant
6. Use the same tone and style as existing headline generation

Create a single compliant headline that maintains the appeal while being compliant.

Output only the new compliant headline.
"""
    
    try:
        import sys
        logger.debug(f"🔍 Python path: {sys.path}")
        
        # Check if we're in the right environment
        try:
            import google.generativeai as genai
        except ImportError as e:
            logger.error(f"❌ CRITICAL: google.generativeai not available in current Python environment")
            logger.error(f"❌ Current Python: {sys.executable}")
            logger.error(f"❌ Python path: {sys.path}")
            logger.error(f"❌ Import error: {e}")
            logger.error(f"❌ SOLUTION: Server must be started with 'poetry run python main.py'")
            raise Exception(f"google.generativeai not available. Server must run in Poetry environment. Use: poetry run python main.py")
        
        import os
        
        # Set up Gemini API key
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise Exception("GOOGLE_API_KEY environment variable not set")
        
        logger.info(f"🔑 Google API Key found: {api_key[:10]}...")
        
        logger.info(f"🔧 Using Gemini 2.5 Flash Image Preview for prompt enhancement")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash-image-preview")
        
        logger.info(f"📤 Sending enhancement prompt to Gemini: {enhancement_prompt[:200]}...")
        response = model.generate_content(enhancement_prompt)
        logger.info(f"📥 Received enhanced prompt from Gemini")
        
        if hasattr(response, 'text') and response.text:
            enhanced_prompt = response.text.strip()
            logger.info(f"✅ Generated enhanced prompt: {enhanced_prompt[:1200]}...")
            return enhanced_prompt
        else:
            logger.warning("⚠️ Gemini returned empty response, using fallback")
            return f"Generate a headline that follows the existing headline generation flow and style for {product_name}, avoids: {evidence}, and applies: {recommendation}. Focus on education and responsible trading while maintaining psychological impact."
            
    except Exception as e:
        logger.error(f"❌ Error enhancing prompt: {e}")
        return f"Generate a headline that follows the existing headline generation flow and style for {product_name}, avoids: {evidence}, and applies: {recommendation}. Focus on education and responsible trading while maintaining psychological impact."
