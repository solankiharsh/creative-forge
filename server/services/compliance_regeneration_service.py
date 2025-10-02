"""
Compliance Regeneration Service
Handles compliance-aware regeneration of content based on Cobocop feedback.
"""

from typing import Dict, Any, List
from loguru import logger


class ComplianceRegenerationService:
    """
    Service to handle compliance-aware regeneration of content.
    """
    
    def __init__(self):
        self.max_retries = 2
        
    async def regenerate_with_compliance_fixes(
        self,
        original_headline: str,
        original_subheadline: str,
        original_visual_description: str,
        compliance_feedback: Dict[str, str],
        product_name: str,
        extracted_params: Dict[str, Any],
        platform_context: List[Dict[str, Any]],
        image_aspect_ratio: str,
        referral_link: str
    ) -> Dict[str, Any]:
        """
        Regenerate content based on compliance feedback.
        Returns regenerated content or original if regeneration fails.
        """
        try:
            logger.info(f"🔄 Starting compliance-aware regeneration")
            logger.info(f"📝 Original headline: {original_headline}")
            logger.info(f"🔍 Compliance evidence: {compliance_feedback.get('evidence', '')}")
            
            # Determine what needs to be regenerated based on evidence
            evidence_raw = compliance_feedback.get("evidence", "")
            evidence = evidence_raw.lower()
            recommendation = compliance_feedback.get("recommendation", "")
            
            # Debug evidence analysis
            self._debug_evidence_analysis(evidence_raw)
            
            regenerated_content = {
                "headline": original_headline,
                "subheadline": original_subheadline,
                "visual_description": original_visual_description,
                "regeneration_applied": False
            }
            
            # Check if headline needs regeneration
            if self._is_headline_issue(evidence_raw):
                logger.info("🎯 HEADLINE ISSUE DETECTED - Regenerating headline using Gemini-enhanced approach")
                logger.info(f"   Evidence suggests headline issue: {evidence}")
                
                # Use the new approach: Gemini enhances prompt, then GPT generates headlines
                from tools.compliance_enhancement_templates import create_compliance_enhanced_headline_generation_prompt
                
                # Create enhanced prompt using Gemini
                enhanced_prompt = create_compliance_enhanced_headline_generation_prompt(
                    original_headline=original_headline,
                    compliance_feedback=compliance_feedback,
                    product_name=product_name,
                    extracted_params=extracted_params,
                    platform_context=platform_context
                )
                
                logger.info(f"🔧 Enhanced prompt created: {enhanced_prompt[:200]}...")
                
                # Use ONLY Gemini approach - no Claude/GPT integration
                logger.info(f"🤖 Using ONLY Gemini approach for headline regeneration")
                from tools.compliance_enhancement_templates import create_compliance_aware_headline_prompt
                enhanced_headline = create_compliance_aware_headline_prompt(
                    original_headline, compliance_feedback
                )
                
                if enhanced_headline != original_headline:
                    regenerated_content["headline"] = enhanced_headline
                    regenerated_content["regeneration_applied"] = True
                    regenerated_content["enhanced_prompt"] = enhanced_prompt  # Store for potential future use
                    logger.info(f"✅ Headline regenerated successfully")
                    logger.info(f"   Original: {original_headline}")
                    logger.info(f"   Enhanced: {enhanced_headline}")
                    logger.info(f"📝 Enhanced prompt available for GPT integration: {enhanced_prompt[:100]}...")
                else:
                    logger.warning("⚠️ Headline regeneration returned same content")
            
            # Check if subheadline needs regeneration
            if self._is_subheadline_issue(evidence_raw):
                logger.info("📝 Regenerating subheadline due to compliance issues")
                logger.info(f"   Evidence suggests subheadline issue: {evidence}")
                from tools.compliance_enhancement_templates import create_compliance_aware_subheadline_prompt
                
                enhanced_subheadline = create_compliance_aware_subheadline_prompt(
                    original_subheadline, compliance_feedback
                )
                
                if enhanced_subheadline != original_subheadline:
                    regenerated_content["subheadline"] = enhanced_subheadline
                    regenerated_content["regeneration_applied"] = True
                    logger.info(f"✅ Subheadline regenerated successfully")
                    logger.info(f"   Original: {original_subheadline}")
                    logger.info(f"   Enhanced: {enhanced_subheadline}")
                else:
                    logger.warning("⚠️ Subheadline regeneration returned same content")
            
            # Check if image needs regeneration
            if self._is_image_issue(evidence_raw):
                logger.info("🖼️ Regenerating image due to compliance issues")
                logger.info(f"   Evidence suggests image issue: {evidence}")
                from tools.compliance_enhancement_templates import create_compliance_aware_image_prompt
                
                enhanced_visual_description = create_compliance_aware_image_prompt(
                    original_visual_description, compliance_feedback
                )
                
                if enhanced_visual_description != original_visual_description:
                    regenerated_content["visual_description"] = enhanced_visual_description
                    regenerated_content["regeneration_applied"] = True
                    logger.info(f"✅ Visual description regenerated successfully")
                    logger.info(f"   Original: {original_visual_description[:100]}...")
                    logger.info(f"   Enhanced: {enhanced_visual_description[:100]}...")
                else:
                    logger.warning("⚠️ Visual description regeneration returned same content")
            
            # Log regeneration summary
            if regenerated_content.get("regeneration_applied", False):
                logger.info("📊 REGENERATION SUMMARY:")
                logger.info(f"   Regeneration applied: YES")
                logger.info(f"   Headline changed: {regenerated_content['headline'] != original_headline}")
                logger.info(f"   Subheadline changed: {regenerated_content['subheadline'] != original_subheadline}")
                logger.info(f"   Visual description changed: {regenerated_content['visual_description'] != original_visual_description}")
            else:
                logger.warning("📊 REGENERATION SUMMARY:")
                logger.warning(f"   Regeneration applied: NO")
                logger.warning(f"   Reason: No content types identified for regeneration")
            
            return regenerated_content
            
        except Exception as e:
            logger.error(f"❌ Error in compliance regeneration: {e}")
            return {
                "headline": original_headline,
                "subheadline": original_subheadline,
                "visual_description": original_visual_description,
                "regeneration_applied": False,
                "error": str(e)
            }
    
    def _is_headline_issue(self, evidence: str) -> bool:
        """Check if evidence suggests headline needs regeneration"""
        evidence_lower = evidence.lower()
        
        # Direct headline references
        headline_keywords = ["headline", "title", "main text", "primary text"]
        
        # Text analysis keywords that suggest headline issues
        text_issue_keywords = [
            "rephrase", "remove", "downplays", "misleading", "misleading claims",
            "guaranteed", "promise", "risk-free", "safe", "sure", "certain",
            "the text", "the wording", "the message", "the claim", "the phrase",
            "implies", "suggests", "exaggerated", "exaggerate", "unlimited",
            "false promises", "misleading", "problematic", "inappropriate", "phrase"
        ]
        
        # Check for quoted text (often indicates specific headline text)
        has_quoted_text = "'" in evidence or '"' in evidence
        
        # Check for action words that suggest text modification
        action_keywords = ["rephrase", "remove", "change", "modify", "revise"]
        
        headline_detected = any(keyword in evidence_lower for keyword in headline_keywords)
        text_issue_detected = any(keyword in evidence_lower for keyword in text_issue_keywords)
        action_detected = any(keyword in evidence_lower for keyword in action_keywords)
        
        logger.info(f"🔍 HEADLINE ANALYSIS:")
        logger.info(f"   Evidence: {evidence}")
        logger.info(f"   Has quoted text: {has_quoted_text}")
        logger.info(f"   Headline keywords found: {headline_detected}")
        logger.info(f"   Text issue keywords found: {text_issue_detected}")
        logger.info(f"   Action keywords found: {action_detected}")
        
        # Headline is likely the issue if:
        # 1. Direct headline reference, OR
        # 2. Text issue + quoted text (specific headline mentioned), OR
        # 3. Text issue + action word (general text modification needed), OR
        # 4. Quoted text + problematic keywords (specific headline with issues)
        result = (headline_detected or 
                 (text_issue_detected and has_quoted_text) or 
                 (text_issue_detected and action_detected) or
                 (has_quoted_text and any(keyword in evidence_lower for keyword in ["implies", "suggests", "exaggerated", "misleading", "problematic"])))
        
        logger.info(f"   Result: {result}")
        return result
    
    def _is_subheadline_issue(self, evidence: str) -> bool:
        """Check if evidence suggests subheadline needs regeneration"""
        evidence_lower = evidence.lower()
        
        # Direct subheadline references
        subheadline_keywords = ["subheadline", "subtitle", "description", "supporting text", "secondary text"]
        
        # Check for quoted text (often indicates specific subheadline text)
        has_quoted_text = "'" in evidence or '"' in evidence
        
        # Check for action words that suggest text modification
        action_keywords = ["rephrase", "remove", "change", "modify", "revise"]
        
        subheadline_detected = any(keyword in evidence_lower for keyword in subheadline_keywords)
        action_detected = any(keyword in evidence_lower for keyword in action_keywords)
        
        logger.info(f"🔍 SUBHEADLINE ANALYSIS:")
        logger.info(f"   Evidence: {evidence}")
        logger.info(f"   Has quoted text: {has_quoted_text}")
        logger.info(f"   Subheadline keywords found: {subheadline_detected}")
        logger.info(f"   Action keywords found: {action_detected}")
        
        # Subheadline is likely the issue if:
        # 1. Direct subheadline reference, OR
        # 2. Action word + quoted text (specific subheadline mentioned)
        result = subheadline_detected or (action_detected and has_quoted_text)
        
        logger.info(f"   Result: {result}")
        return result
    
    def _is_image_issue(self, evidence: str) -> bool:
        """Check if evidence suggests image needs regeneration"""
        evidence_lower = evidence.lower()
        
        # Direct image references
        image_keywords = ["image", "visual", "picture", "photo", "graphic", "illustration", "visual content"]
        
        # Check for action words that suggest image modification
        action_keywords = ["rephrase", "remove", "change", "modify", "revise", "replace"]
        
        image_detected = any(keyword in evidence_lower for keyword in image_keywords)
        action_detected = any(keyword in evidence_lower for keyword in action_keywords)
        
        logger.info(f"🔍 IMAGE ANALYSIS:")
        logger.info(f"   Evidence: {evidence}")
        logger.info(f"   Image keywords found: {image_detected}")
        logger.info(f"   Action keywords found: {action_detected}")
        
        # Image is likely the issue if:
        # 1. Direct image reference, OR
        # 2. Action word + image reference
        result = image_detected or (action_detected and image_detected)
        
        logger.info(f"   Result: {result}")
        return result
    
    def _debug_evidence_analysis(self, evidence: str) -> None:
        """Debug function to analyze evidence and help understand detection issues"""
        logger.info(f"🔍 DETAILED EVIDENCE ANALYSIS:")
        logger.info(f"   Raw evidence: {evidence}")
        
        evidence_lower = evidence.lower()
        
        # Check for quoted text
        has_single_quotes = "'" in evidence
        has_double_quotes = '"' in evidence
        logger.info(f"   Has single quotes: {has_single_quotes}")
        logger.info(f"   Has double quotes: {has_double_quotes}")
        
        # Extract quoted text - handle apostrophes in contractions like "What's"
        import re
        # Use a more robust regex that handles contractions
        single_quoted = re.findall(r"'([^']*(?:'[^']*)*?)'", evidence)
        double_quoted = re.findall(r'"([^"]*)"', evidence)
        logger.info(f"   Single quoted text: {single_quoted}")
        logger.info(f"   Double quoted text: {double_quoted}")
        
        # Check for problematic keywords
        problematic_keywords = ["implies", "suggests", "exaggerated", "misleading", "problematic", "unlimited", "guaranteed", "promise"]
        found_problematic = [kw for kw in problematic_keywords if kw in evidence_lower]
        logger.info(f"   Problematic keywords found: {found_problematic}")
        
        # Check for action keywords
        action_keywords = ["rephrase", "remove", "change", "modify", "revise", "replace"]
        found_actions = [kw for kw in action_keywords if kw in evidence_lower]
        logger.info(f"   Action keywords found: {found_actions}")
        
        # Check for headline-specific keywords
        headline_keywords = ["headline", "title", "main text", "primary text", "the phrase"]
        found_headline = [kw for kw in headline_keywords if kw in evidence_lower]
        logger.info(f"   Headline keywords found: {found_headline}")
        
        # Overall assessment
        logger.info(f"🔍 ANALYSIS SUMMARY:")
        logger.info(f"   Evidence contains quoted text: {has_single_quotes or has_double_quotes}")
        logger.info(f"   Evidence contains problematic content: {len(found_problematic) > 0}")
        logger.info(f"   Evidence suggests action needed: {len(found_actions) > 0}")
        logger.info(f"   Evidence directly mentions headline: {len(found_headline) > 0}")
        
        # Prediction
        likely_headline_issue = (
            (has_single_quotes or has_double_quotes) and len(found_problematic) > 0
        ) or len(found_headline) > 0 or (
            len(found_problematic) > 0 and len(found_actions) > 0
        )
        
        logger.info(f"   LIKELY HEADLINE ISSUE: {likely_headline_issue}")
        logger.info(f"   REASONING: {'Quoted text + problematic keywords' if (has_single_quotes or has_double_quotes) and len(found_problematic) > 0 else 'Direct headline reference' if len(found_headline) > 0 else 'Problematic + action keywords' if len(found_problematic) > 0 and len(found_actions) > 0 else 'No clear indicators'}")


# Create singleton instance
compliance_regeneration_service = ComplianceRegenerationService()
