"""
Visual Ad Generation Service with Sophisticated Prompts from master.py
Orchestrates the complete workflow for generating visual trading platform ads using:
- Whipple methodology (5 visual approaches)
- Tree of Thoughts framework
- Sophisticated prompt engineering from master.py
"""

import logging
import re
import json
import uuid
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime

from services.claude_service import claude_service
from services.tool_service import tool_service
from services.document_service import document_service
from services.compliance_service import compliance_service
from tools.utils.image_generation_core import generate_image_with_provider
from services.config_service import config_service
import base64

logger = logging.getLogger(__name__)

# Sophisticated Visual Generation Methodology from master.py
IMAGE_GENERATION_PROMPT = """
<objective>
You are a highly imaginative creative director with a track record of award-winning social campaigns.
Core principle: Push beyond finance clichés into unexpected human moments that surprise and dont use common stock images.
</objective>

<creative_permission>
You have full creative freedom to interpret this headline.
Don't analyze individual words - understand the feeling and benefit.
Your goal: Create something so interesting and delightful as well as believable that viewers screenshot it.
Rules are guidelines, not prison bars. Break them if it serves the idea.
Choose freely between human moments and powerful object/environment metaphors - whatever tells the story best.
</creative_permission>

<mobile_viewing_psychology>
- Thumb-stop rule: 0.8 seconds to grab attention
- Sound-off: Visual must work without audio
- One clear benefit to remember
- Transform complexity into simplicity
</mobile_viewing_psychology>

<deriv_voice>
- Confident but approachable
- Modern fintech savvy
- Global clarity (works across cultures)
Never: Jargony, elitist, intimidating
</deriv_voice>

<analysis_and_method_selection>
STEP 1: UNDERSTAND THE HEADLINE'S CORE MESSAGE
- What is the primary benefit/promise?
- What emotion should viewers feel?
- What action do we want to inspire?

STEP 1.5: ABSURDIST TRIGGER DETECTION
Check if headline contains these trigger patterns:
- "Zero effort" / "No effort" → Show ultimate laziness (sloth, sleeping)
- "Anyone can" / "Everyone can" → Show literally ANYONE (animals, babies)
- "Autopilot" / "Automatic" → Show no human involvement needed
- "Set and forget" → Show forgotten/dusty but still working
- "So easy" / "Simple" / "Effortless" → Push to absurd extremes
- "Same results" / "Same profit" → Show unlikely subjects achieving same
- "While you sleep" / "In your sleep" → Show literally sleeping
- Superlatives about ease: "easiest", "simplest" → Maximum absurdity

If ANY of these patterns detected → STRONGLY CONSIDER Absurdist Take

STEP 2: CONTEXTUAL METHOD SELECTION
Instead of keyword triggers, choose based on MEANING:

FOR METAPHORICAL (use when):
- Headline has clear action/benefit that objects can embody
- Sports/competition/achievement themes
- Time-sensitive benefits
- Simple, singular concepts
Examples: "beating markets" → winning race, "perfect timing" → catching toast

FOR CONCEPTUAL MANIPULATION (use when):
- Headline explicitly mentions transformation/change
- Clear before/after story exists
- TWO distinct states need showing
REALITY FILTER: Both states must exist in same plausible location

FOR OPPOSITE VIEW (use when):
- Headline addresses fears/problems
- "Without X" stories are powerful
- Showing consequences adds urgency
- Loss/missing out themes

FOR ABSOLUTE CLAIM (use when):
- Genuinely extreme benefits
- "Ultimate/best/top" with visual proof needed
- Records/achievements to celebrate

STEP 3: PLAUSIBILITY CHECK
Before confirming method:
- Could this happen in real life?
- Would viewers instantly understand?
- Does it feel relatable, not alien?
You must use different methods in rotation.
If NO → Default to METAPHORICAL
</analysis_and_method_selection>

<whipple_methods>
1. METAPHORICAL_THINKING
   - Toast popping = perfect timing
   - Mountain reflection = seeing full opportunity
   - Knife precision = sharp prices
   - Rule: Object must BE the benefit, not symbolize it

2. CONCEPTUAL_MANIPULATION
   - Split scenes showing transformation
   - Multiple perspectives of same moment
   - Before/after in single frame
   - Rule: Make abstract concepts physically visible

3. THE_OPPOSITE_VIEW
   - Empty tennis court = missed opportunities
   - Overflowing coffee = losing on spreads
   - Melting ice cream = money loss
   - Rule: Show consequence of NOT having the benefit

4. THE_ABSOLUTE_CLAIM
   - Splitting rice grain = ultimate precision
   - Bullet train vs runner = ultimate speed
   - Ancient oak in storm = ultimate reliability
   - Rule: Show impossible levels of the benefit

5. THE_ABSURDIST_TAKE
   - Sloth achieving same returns = ultimate ease (LITERALLY trading, returns visible)
   - Cat executing perfect trades = no skill required (sitting at desk like trader)
   - Baby making profits = so simple a baby can do it (actually using the app)
   - Houseplant earning returns = zero effort needed (phone propped, profits shown)
   - Rule: Stage unlikely subjects AS ACTUAL TRADERS with visible success
   - CRITICAL: Must be photographically convincing and naturally believable despite being absurd
</whipple_methods>

<visual_standards>
Photorealistic everyday moments (no CGI/stylized)
- Human presence when concept requires (25-60 years, diverse)
- Real-world settings (cafés, markets, homes, urban environments)
- Natural lighting (golden hour, soft daylight)
- ONE coral-red (#FF444F) accent item
- NO charts, trading screens, or Deriv branding

Composition rules:
- Rule of thirds for focal point placement
- Leading lines toward benefit/action
- Negative space for clarity at highway speeds
- Depth via foreground/middle/background layers
- Single focal action, multiple supporting details
- High contrast focal point for peripheral vision
</visual_standards>

<instructions>
1. Extract core benefit from headline
2. Follow analysis steps above for method selection
3. Create 100-150 word photorealistic description
4. Ensure instant understanding without audio
5. Include coral-red accent naturally
6. Output in JSON format
</instructions>

<document_template>
{
    "headline": "[original headline]",
    "concept": {
        "method": "[Metaphorical/Manipulation/Opposite/Absolute/Absurdist]",
        "visual": "[100-150 word photorealistic description]",
        "placement": "reels",
        "safe_zones": {
            "top_margin": "14%",
            "bottom_margin": "14%",
            "text_position": "center"
        },
        "overlay_plan": "minimal_top",
        "sound_off_clear": true,
        "benefit_integration": "[how benefit appears naturally]",
        "coral_accent": "[specific coral-red item]",
        "instant_understanding": "[what viewer realizes immediately]"
    }
}
</document_template>
"""

@dataclass
class AdConcept:
    concept_name: str
    description: str
    visual_style: str
    emotional_trigger: str
    target_audience: str
    inspiration: str  # e.g., "Apple's Think Different", "Nike's Just Do It"

@dataclass
class AdContent:
    headline: str
    subheadline: str
    disclaimer: str
    call_to_action: str
    visual_description: str
    aspect_ratio: str

@dataclass
class GeneratedAd:
    id: str
    concept: AdConcept
    content: AdContent
    image_url: Optional[str] = None
    compliance_score: Optional[int] = None
    compliance_level: Optional[str] = None
    generated_at: Optional[datetime] = None

@dataclass
class AdCampaign:
    campaign_brief: str
    primary_objective: str
    brand_tone: str
    target_audience: str

@dataclass
class PlatformContextAssessment:
    """Model for context assessment results"""
    needs_additional_context: bool
    relevant_platforms: List[str]
    reasoning: str

@dataclass
class PlatformContextSummary:
    """Model for summarized platform context"""
    platform_name: str
    relevant_content: str
    key_features: List[str]

@dataclass
class SimpleCopy:
    headline: str
    subHeadline: str
    copy: str

@dataclass
class WhatsAppTelegramAd:
    headline: str
    subHeadline: str
    copy: str
    display_img_url: str
    original_img_url: str
    visual_description: str
    visual_benefit_integration: str
    visual_method: str
    visual_instant_understanding: str
    copy_text_psychological_elements_used: str
    image_id: Optional[str] = None
    compliance_result: Optional[Dict[str, Any]] = None
    compliance_error: Optional[str] = None

class VisualAdGenerationService:
    def __init__(self):
        self.concept_templates = [
            {
                "name": "Think Different",
                "description": "Revolutionary, innovative approach that challenges conventional thinking",
                "visual_style": "Minimalist, clean, bold typography with striking visuals",
                "emotional_trigger": "Curiosity, Innovation, Breaking Barriers",
                "inspiration": "Apple's Think Different campaign"
            },
            {
                "name": "Just Do It",
                "description": "Motivational, action-oriented messaging that inspires immediate action",
                "visual_style": "Dynamic, energetic, featuring real people in action",
                "emotional_trigger": "Motivation, Achievement, Determination",
                "inspiration": "Nike's Just Do It campaign"
            },
            {
                "name": "Master the Game",
                "description": "Professional, expertise-focused messaging for serious traders",
                "visual_style": "Professional, sophisticated, charts and data visualization",
                "emotional_trigger": "Competence, Mastery, Professional Growth",
                "inspiration": "Professional trading platforms"
            },
            {
                "name": "Learn and Grow",
                "description": "Educational, supportive approach for beginners",
                "visual_style": "Friendly, approachable, learning-focused imagery",
                "emotional_trigger": "Learning, Growth, Support",
                "inspiration": "Educational platforms like Khan Academy"
            },
            {
                "name": "Join the Elite",
                "description": "Exclusive, premium positioning for advanced traders",
                "visual_style": "Luxury, premium, exclusive imagery with sophisticated design",
                "emotional_trigger": "Exclusivity, Status, Premium Quality",
                "inspiration": "Luxury brand campaigns"
            }
        ]

    async def generate_visual_ads(
        self, 
        document_content: str,
        optional_text: str = "",
        target_audience: str = "beginner_traders",
        num_ads: int = 10
    ) -> List[GeneratedAd]:
        """
        Complete workflow for generating visual trading platform ads
        """
        try:
            # Step 1: Extract key information from document
            extracted_info = await self._extract_document_insights(document_content, optional_text)
            
            # Step 2: Generate diverse ad concepts
            concepts = await self._generate_ad_concepts(extracted_info, target_audience)
            
            # Step 3: Generate content for each concept
            ads = []
            for i, concept in enumerate(concepts[:num_ads]):
                try:
                    # Generate content for this concept
                    content = await self._generate_ad_content(concept, extracted_info)
                    
                    # Generate visual ad
                    ad = await self._generate_visual_ad(concept, content, extracted_info)
                    ads.append(ad)
                    
                    logger.info(f"Generated ad {i+1}/{num_ads}: {concept.concept_name}")
                    
                except Exception as e:
                    logger.error(f"Error generating ad {i+1}: {e}")
                    continue
            
            return ads
            
        except Exception as e:
            logger.error(f"Error in visual ad generation workflow: {e}")
            raise

    async def _extract_document_insights(self, document_content: str, optional_text: str) -> Dict[str, Any]:
        """Extract key insights from document and optional text"""
        try:
            # Use document service to analyze the content
            analysis = document_service.analyze_campaign_context(document_content)
            
            # Combine with optional text
            combined_content = f"{document_content}\n\nAdditional context: {optional_text}"
            
            # Extract key themes using Claude
            extraction_prompt = f"""
            Analyze this trading platform document and extract key insights for ad generation:
            
            Document Content:
            {combined_content}
            
            Please extract:
            1. Key value propositions
            2. Target audience characteristics
            3. Main benefits/features
            4. Brand personality traits
            5. Competitive advantages
            6. Emotional triggers that would resonate
            
            Return as JSON with these fields.
            """
            
            insights = await self._generate_content_with_claude(extraction_prompt)
            
            return {
                "document_analysis": analysis,
                "extracted_insights": insights,
                "combined_content": combined_content
            }
            
        except Exception as e:
            logger.error(f"Error extracting document insights: {e}")
            return {
                "document_analysis": {},
                "extracted_insights": "Trading platform focused on education and skill development",
                "combined_content": f"{document_content}\n\n{optional_text}"
            }

    async def _generate_ad_concepts(self, extracted_info: Dict[str, Any], target_audience: str) -> List[AdConcept]:
        """Generate diverse ad concepts based on document insights"""
        try:
            concepts_prompt = f"""
            Based on this trading platform analysis, generate 10 diverse ad concepts:
            
            Document Insights:
            {extracted_info.get('extracted_insights', '')}
            
            Target Audience: {target_audience}
            
            Create concepts inspired by successful campaigns like:
            - Apple's "Think Different" (innovation, simplicity)
            - Nike's "Just Do It" (motivation, action)
            - Professional trading platforms (expertise, data)
            - Educational platforms (learning, growth)
            - Luxury brands (exclusivity, premium)
            
            For each concept, provide:
            1. concept_name: Creative name for the concept
            2. description: What makes this concept unique
            3. visual_style: How it should look visually
            4. emotional_trigger: What emotion it should evoke
            5. target_audience: Who this appeals to
            6. inspiration: Which successful campaign inspired this
            
            Return as JSON array of 10 concepts.
            """
            
            concepts_response = await self._generate_content_with_claude(concepts_prompt)
            logger.info("*****************CONCEPTS RESPONSE START*****************")
            logger.info(concepts_response)
            logger.info("*****************CONCEPTS RESPONSE END*****************")
            # Parse the response and create AdConcept objects
            concepts = []
            try:
                concepts_data = json.loads(concepts_response)
                for concept_data in concepts_data:
                    concepts.append(AdConcept(
                        concept_name=concept_data.get('concept_name', ''),
                        description=concept_data.get('description', ''),
                        visual_style=concept_data.get('visual_style', ''),
                        emotional_trigger=concept_data.get('emotional_trigger', ''),
                        target_audience=concept_data.get('target_audience', target_audience),
                        inspiration=concept_data.get('inspiration', '')
                    ))
            except json.JSONDecodeError:
                # Fallback to template concepts if parsing fails
                concepts = self._get_fallback_concepts(target_audience)
            
            return concepts[:10]  # Ensure we don't exceed 10
            
        except Exception as e:
            logger.error(f"Error generating ad concepts: {e}")
            return self._get_fallback_concepts(target_audience)

    async def _generate_ad_content(self, concept: AdConcept, extracted_info: Dict[str, Any]) -> AdContent:
        """Generate headline, subheadline, and other content for a concept"""
        try:
            content_prompt = f"""
            Create compelling ad content for this trading platform concept:
            
            Concept: {concept.concept_name}
            Description: {concept.description}
            Visual Style: {concept.visual_style}
            Emotional Trigger: {concept.emotional_trigger}
            Inspiration: {concept.inspiration}
            
            Document Insights:
            {extracted_info.get('extracted_insights', '')}
            
            Create:
            1. headline: Main attention-grabbing headline (5-8 words)
            2. subheadline: Supporting message (10-15 words)
            3. disclaimer: Trading risk disclaimer (required for compliance)
            4. call_to_action: Action button text (2-4 words)
            5. visual_description: Detailed description of what the image should show
            6. aspect_ratio: Best aspect ratio for this ad (1:1, 16:9, 4:3, 3:4, 9:16)
            
            Ensure compliance with trading platform regulations.
            Return as JSON.
            """
            
            content_response = await self._generate_content_with_claude(content_prompt)
            
            try:
                content_data = json.loads(content_response)
                return AdContent(
                    headline=content_data.get('headline', 'Learn Professional Trading'),
                    subheadline=content_data.get('subheadline', 'Master the markets with expert guidance'),
                    disclaimer=content_data.get('disclaimer', 'Trading involves risk. Past performance does not guarantee future results.'),
                    call_to_action=content_data.get('call_to_action', 'Get Started'),
                    visual_description=content_data.get('visual_description', 'Professional trading education visual'),
                    aspect_ratio=content_data.get('aspect_ratio', '16:9')
                )
            except json.JSONDecodeError:
                return self._get_fallback_content(concept)
                
        except Exception as e:
            logger.error(f"Error generating ad content: {e}")
            return self._get_fallback_content(concept)

    async def _generate_visual_ad(self, concept: AdConcept, content: AdContent, extracted_info: Dict[str, Any]) -> GeneratedAd:
        """Generate the actual visual ad using image generation tools"""
        try:
            # Create comprehensive prompt for image generation
            image_prompt = self._create_image_prompt(concept, content, extracted_info)
            
            # Generate image using existing tools
            image_url = await self._generate_image_with_internal_tools(
                prompt=image_prompt,
                aspect_ratio=content.aspect_ratio
            )
            
            # Check compliance
            compliance_result = compliance_service.validate_social_ads([{
                "headline": content.headline,
                "description": content.subheadline,
                "cta": content.call_to_action
            }])
            
            # Create the generated ad
            ad = GeneratedAd(
                id=str(uuid.uuid4()),
                concept=concept,
                content=content,
                image_url=image_url,
                compliance_score=compliance_result.get('score', 0),
                compliance_level=compliance_result.get('level', 'unknown'),
                generated_at=datetime.now()
            )
            
            return ad
            
        except Exception as e:
            logger.error(f"Error generating visual ad: {e}")
            # Return ad without image if generation fails
            return GeneratedAd(
                id=str(uuid.uuid4()),
                concept=concept,
                content=content,
                image_url=None,
                compliance_score=0,
                compliance_level='error',
                generated_at=datetime.now()
            )

    def _validate_required_api_keys(self):
        """Validate that required API keys are configured for ad generation"""
        import os
        from loguru import logger
        
        missing_keys = []
        
        # Check OpenAI API key (needed for text generation)
        # First try environment variables (deployment), then config service (local)
        openai_api_key = os.getenv('OPENAI_API_KEY')
        if not openai_api_key:
            openai_config = config_service.app_config.get('openai', {})
            openai_api_key = openai_config.get('api_key')
        
        if not openai_api_key:
            missing_keys.append("OpenAI API key")
        
        # Check Google API key (needed for image generation)
        # First try environment variables (deployment), then config service (local)
        google_api_key = os.getenv('GOOGLE_API_KEY')
        if not google_api_key:
            google_config = config_service.app_config.get('google', {})
            google_api_key = google_config.get('api_key')
        
        if not google_api_key:
            missing_keys.append("Google API key")
        
        # Log what we found for debugging
        logger.info(f"🔑 Visual Ad Service API Key validation:")
        logger.info(f"   • OpenAI API key: {'✅ Found' if openai_api_key else '❌ Missing'}")
        logger.info(f"   • Google API key: {'✅ Found' if google_api_key else '❌ Missing'}")
        
        # Check Anthropic API key (needed for Claude service)
        # anthropic_config = config_service.app_config.get('anthropic', {})
        # if not anthropic_config.get('api_key'):
        #     missing_keys.append("Anthropic API key")
        
        if missing_keys:
            missing_keys_str = ", ".join(missing_keys)
            logger.error(f"❌ Missing API keys in Visual Ad Service: {missing_keys_str}")
            raise ValueError(
                f"Missing API keys: {missing_keys_str}. Go to Settings (top right corner) → Configure API keys and save."
            )

    def _create_image_prompt(self, concept: AdConcept, content: AdContent, extracted_info: Dict[str, Any]) -> str:
        """Create a detailed prompt for image generation"""
        prompt = f"""
        Create a professional trading platform advertisement image with the following specifications:
        
        CONCEPT: {concept.concept_name}
        STYLE: {concept.visual_style}
        EMOTIONAL TRIGGER: {concept.emotional_trigger}
        
        VISUAL ELEMENTS:
        - {content.visual_description}
        - Professional, high-quality design
        - Clean, modern aesthetic
        - Appropriate for trading/finance industry
        
        TEXT ELEMENTS (to be overlaid):
        - Main headline: "{content.headline}"
        - Subheadline: "{content.subheadline}"
        - Call-to-action: "{content.call_to_action}"
        - Disclaimer: "{content.disclaimer}"
        
        DESIGN REQUIREMENTS:
        - {content.aspect_ratio} aspect ratio
        - Space for logo placement (top-left corner)
        - Readable text areas
        - Professional color scheme
        - High contrast for text readability
        
        INSPIRATION: {concept.inspiration}
        
        Create a visually striking, professional advertisement that would work well for a trading platform.
        """
        
        return prompt.strip()

    def _get_fallback_concepts(self, target_audience: str) -> List[AdConcept]:
        """Fallback concepts if AI generation fails"""
        concepts = []
        for template in self.concept_templates:
            concepts.append(AdConcept(
                concept_name=template["name"],
                description=template["description"],
                visual_style=template["visual_style"],
                emotional_trigger=template["emotional_trigger"],
                target_audience=target_audience,
                inspiration=template["inspiration"]
            ))
        return concepts

    def _get_fallback_content(self, concept: AdConcept) -> AdContent:
        """Fallback content if AI generation fails"""
        return AdContent(
            headline="Learn Professional Trading",
            subheadline="Master the markets with expert guidance and proven strategies",
            disclaimer="Trading involves risk. Past performance does not guarantee future results.",
            call_to_action="Get Started",
            visual_description=f"Professional {concept.concept_name.lower()} style trading advertisement",
            aspect_ratio="16:9"
        )

    async def regenerate_ad_variations(self, base_ad: GeneratedAd, variation_type: str) -> List[GeneratedAd]:
        """Generate variations of an existing ad"""
        try:
            variations = []
            
            if variation_type == "headlines":
                # Generate new headlines for the same concept
                new_headlines = await self._generate_headline_variations(base_ad.concept, base_ad.content)
                for headline in new_headlines:
                    new_content = AdContent(
                        headline=headline,
                        subheadline=base_ad.content.subheadline,
                        disclaimer=base_ad.content.disclaimer,
                        call_to_action=base_ad.content.call_to_action,
                        visual_description=base_ad.content.visual_description,
                        aspect_ratio=base_ad.content.aspect_ratio
                    )
                    # Regenerate image with new headline
                    new_ad = await self._generate_visual_ad(base_ad.concept, new_content, {})
                    variations.append(new_ad)
            
            elif variation_type == "concepts":
                # Generate new concepts with similar style
                new_concepts = await self._generate_concept_variations(base_ad.concept)
                for concept in new_concepts:
                    new_content = await self._generate_ad_content(concept, {})
                    new_ad = await self._generate_visual_ad(concept, new_content, {})
                    variations.append(new_ad)
            
            return variations
            
        except Exception as e:
            logger.error(f"Error generating ad variations: {e}")
            return []

    async def _generate_headline_variations(self, concept: AdConcept, content: AdContent) -> List[str]:
        """Generate alternative headlines for a concept"""
        try:
            prompt = f"""
            Generate 5 alternative headlines for this trading platform ad concept:
            
            Original: "{content.headline}"
            Concept: {concept.concept_name}
            Style: {concept.visual_style}
            Emotional Trigger: {concept.emotional_trigger}
            
            Create headlines that:
            - Are 5-8 words long
            - Match the concept's emotional trigger
            - Are compliant with trading regulations
            - Are attention-grabbing and memorable
            
            Return as JSON array of 5 headlines.
            """
            
            response = await self._generate_content_with_claude(prompt)
            try:
                return json.loads(response)
            except json.JSONDecodeError:
                return [
                    "Master Trading Like a Pro",
                    "Transform Your Trading Skills",
                    "Join Successful Traders Today",
                    "Learn Professional Trading Methods",
                    "Start Your Trading Journey"
                ]
        except Exception as e:
            logger.error(f"Error generating headline variations: {e}")
            return ["Learn Professional Trading"]

    async def _generate_concept_variations(self, base_concept: AdConcept) -> List[AdConcept]:
        """Generate alternative concepts with similar style"""
        try:
            prompt = f"""
            Generate 3 alternative ad concepts inspired by this successful concept:
            
            Base Concept: {base_concept.concept_name}
            Description: {base_concept.description}
            Style: {base_concept.visual_style}
            Inspiration: {base_concept.inspiration}
            
            Create variations that:
            - Maintain similar emotional appeal
            - Use different visual approaches
            - Target the same audience
            - Are equally compelling
            
            Return as JSON array with concept_name, description, visual_style, emotional_trigger, inspiration.
            """
            
            response = await self._generate_content_with_claude(prompt)
            try:
                concepts_data = json.loads(response)
                variations = []
                for concept_data in concepts_data:
                    variations.append(AdConcept(
                        concept_name=concept_data.get('concept_name', ''),
                        description=concept_data.get('description', ''),
                        visual_style=concept_data.get('visual_style', ''),
                        emotional_trigger=concept_data.get('emotional_trigger', ''),
                        target_audience=base_concept.target_audience,
                        inspiration=concept_data.get('inspiration', '')
                    ))
                return variations
            except json.JSONDecodeError:
                return self._get_fallback_concepts(base_concept.target_audience)[:3]
        except Exception as e:
            logger.error(f"Error generating concept variations: {e}")

    async def _generate_content_with_claude(self, prompt: str) -> str:
        """Generate content using Claude service"""
        try:
            # Use the existing generate_headlines method as a template
            # We'll modify the prompt to get structured content
            result = await claude_service.generate_headlines(prompt, {})
            if isinstance(result, list) and len(result) > 0:
                return result[0]  # Return first result as string
            return str(result) if result else "Generated content"
        except Exception as e:
            logger.error(f"Error generating content with Claude: {e}")
            return "Generated content"

    async def _generate_image_with_internal_tools(self, prompt: str, aspect_ratio: str) -> str:
        """Generate image using the same approach as canvas system"""
        try:
            # Use the same image generation function that canvas uses
            # This is the core function that all the tools use internally
            result = await generate_image_with_provider(
                canvas_id='visual-ad-generation',
                session_id='visual-ads-session',
                provider='google',  # Start with Google (working in canvas)
                model='imagen-4.0-generate-preview-06-06',
                prompt=prompt,
                aspect_ratio=aspect_ratio,
            )
            
            if result:
                logger.info(f"Successfully generated image with Google Imagen 4")
                # Extract the actual URL from the result string
                # Result format: "image generated successfully ![image_id: filename.png](http://localhost:57988/api/file/filename.png)"
                url_match = re.search(r'\(([^)]+)\)', result)
                if url_match:
                    image_url = url_match.group(1)
                    logger.info(f"Extracted image URL: {image_url}")
                    return image_url
                else:
                    logger.warning(f"Could not extract URL from result: {result}")
                    return None
            
            # If Google fails, try OpenAI
            result = await generate_image_with_provider(
                canvas_id='visual-ad-generation',
                session_id='visual-ads-session',
                provider='openai',
                model='gpt-image-1',
                prompt=prompt,
                aspect_ratio=aspect_ratio,
            )
            
            if result:
                logger.info(f"Successfully generated image with OpenAI GPT Image 1")
                # Extract the actual URL from the result string
                url_match = re.search(r'\(([^)]+)\)', result)
                if url_match:
                    image_url = url_match.group(1)
                    logger.info(f"Extracted image URL: {image_url}")
                    return image_url
                else:
                    logger.warning(f"Could not extract URL from result: {result}")
                    return None
            
            # If all models fail, return a placeholder
            logger.error("All image generation models failed")
            return None
            
        except Exception as e:
            logger.error(f"Error generating image with internal tools: {e}")
            return None



    async def generate_enhanced_simple_rag_based_whatsapp_telegram_ads(
        self,
        product_name: str,
        referral_link: str,
        num_ads: int = 3,
        image_aspect_ratio: str = "16:9"
    ) -> List[WhatsAppTelegramAd]:
        """
        SIMPLIFIED workflow for generating premium visual trading platform ads:
        Product → Parameters → Headlines → Subheadlines → Copy → Images
        """
        try:
            # Validate required API keys before starting
            self._validate_required_api_keys()
            
            # Start overall timer
            start_time = time.time()
            logger.info(f"Starting SIMPLIFIED ad generation for {product_name} - {num_ads} ads")
            logger.info(f"⏱️  TOTAL TIMER: Starting at {time.strftime('%H:%M:%S', time.localtime(start_time))}")
            
            # Step 1: Retrieve product document
            step1_start = time.time()
            from tools.simple_platform_rag import get_product_document
            product_doc = get_product_document(product_name)
            step1_time = time.time() - step1_start
            logger.info(f"Step 1: Product document retrieved - {step1_time:.2f}s")
            
            # Step 2: Extract structured parameters from product document
            step2_start = time.time()
            from tools.campaign_description_generator import campaign_description_generator_func
            # Rename Cfds to CFDs
            if product_name.lower() == "cfds":
                product_name = "CFDs"
            campaign_result = campaign_description_generator_func(
                product_name=product_name,
                product_document=product_doc,
                target_platform="WhatsApp/Telegram",
                campaign_goal="user acquisition and engagement"
            )

            from tools.simple_platform_rag import assess_and_retrieve_platform_context
            
            # Step 2.5: Assess and retrieve platform context
            assessment, platform_summaries = assess_and_retrieve_platform_context(campaign_result)
            logger.info(f"Platform context assessment: {assessment.needs_additional_context}, platforms: {assessment.relevant_platforms}")
            
            if not campaign_result.get("success", False):
                error_msg = campaign_result.get("error", "Unknown error")
                raise ValueError(f"Failed to extract structured parameters from {product_name} document: {error_msg}")

            extracted_params = campaign_result["extracted_parameters"]
            extracted_params["product_name"] = product_name
            step2_time = time.time() - step2_start
            logger.info(f"Step 2: Structured parameters extracted for {product_name} - {step2_time:.2f}s")
            
            # Step 3: Generate multiple headlines directly (no concept layer)
            step3_start = time.time()
            from tools.advanced_headline_generator import advanced_headline_generator_impl
            
            # Pass extracted parameters directly to headline generation
            headlines_result = advanced_headline_generator_impl(
                extracted_params,
                num_ads,
                True
            )
            
            if not headlines_result.get("success", False):
                error_msg = headlines_result.get("error", "Unknown error")
                raise ValueError(f"Failed to generate headlines for {product_name}: {error_msg}")
            
            headlines = headlines_result.get("headlines", [])
            if len(headlines) != num_ads:
                raise ValueError(f"Generated {len(headlines)} headlines, but {num_ads} requested for {product_name}")
            
            step3_time = time.time() - step3_start
            logger.info(f"Step 3: Generated {len(headlines)} headlines - {step3_time:.2f}s")
            
            # Step 4: Generate copy and images for each headline IN PARALLEL
            step4_start = time.time()
            from tools.copy_text_generator import copy_text_generator_func
            from tools.visual_description_generator import visual_description_generator_func
            from tools.simple_image_generator import generate_simple_image
            from tools.simple_copy_refiner import generate_final_copy, finalize_copy
            from tools.overlay_text_on_image import create_branded_ad
            import base64

            # Add product_name to extracted_params for copy generation
            extracted_params['product_name'] = product_name
            
            # Convert platform summaries to dictionary format expected by copy_text_generator_func
            platform_context = []
            for summary in platform_summaries:
                platform_context.append({
                    "platform_name": summary.platform_name,
                    "relevant_content": summary.relevant_content,
                    "key_features": summary.key_features
                })
            
            # Execute all tasks in parallel using ThreadPoolExecutor
            logger.info(f"Step 4: Starting parallel processing of {len(headlines)} ads")
            whatsapp_telegram_ads = []
            
            with ThreadPoolExecutor(max_workers=num_ads) as executor:
                # Submit all tasks to the thread pool
                future_to_index = {}
                for i, headline_data in enumerate(headlines):
                    future = executor.submit(
                        self._process_single_headline,
                        headline_data=headline_data,
                        index=i,
                        product_name=product_name,
                        extracted_params=extracted_params,
                        platform_context=platform_context,
                        image_aspect_ratio=image_aspect_ratio,
                        referral_link=referral_link
                    )
                    future_to_index[future] = i
                
                # Collect results as they complete
                results = [None] * len(headlines)
                failed_count = 0
                for future in as_completed(future_to_index):
                    index = future_to_index[future]
                    try:
                        result = future.result()
                        results[index] = result
                        logger.info(f"Completed processing headline {index + 1}")
                    except Exception as e:
                        logger.error(f"Error processing headline {index + 1}: {e}")
                        results[index] = None  # Mark as failed
                        failed_count += 1
                        continue  # Continue processing other ads
                
                # Filter out None results (failed ads)
                whatsapp_telegram_ads = [result for result in results if result is not None]
                
                # Validate that we have some successful results
                if not whatsapp_telegram_ads:
                    raise ValueError("All ads failed to generate")
                elif failed_count > 0:
                    logger.warning(f"Only {len(whatsapp_telegram_ads)}/{len(headlines)} ads generated successfully ({failed_count} failed)")
            
            step4_time = time.time() - step4_start
            total_time = time.time() - start_time
            
            # Final timing summary
            success_rate = (len(whatsapp_telegram_ads) / num_ads) * 100
            logger.info(f"Step 4: Parallel ad generation completed: {len(whatsapp_telegram_ads)}/{num_ads} ads generated successfully ({success_rate:.1f}% success rate) - {step4_time:.2f}s")
            logger.info(f"⏱️  TOTAL TIMER SUMMARY:")
            logger.info(f"   Step 1 (Product Document): {step1_time:.2f}s")
            logger.info(f"   Step 2 (Parameters): {step2_time:.2f}s") 
            logger.info(f"   Step 3 (Headlines): {step3_time:.2f}s")
            logger.info(f"   Step 4 (Parallel Ads): {step4_time:.2f}s")
            logger.info(f"   TOTAL TIME: {total_time:.2f}s ({total_time/60:.1f} minutes)")
            logger.info(f"⏱️  TOTAL TIMER: Completed at {time.strftime('%H:%M:%S', time.localtime(time.time()))}")
            
            logger.info(f"SIMPLIFIED ad generation completed: {len(whatsapp_telegram_ads)} ads generated in parallel")
            return whatsapp_telegram_ads
            
        except Exception as e:
            logger.error(f"Error in SIMPLIFIED visual ad generation workflow: {e}")
            raise

    def _process_single_headline(
        self,
        headline_data: Any,
        index: int,
        product_name: str,
        extracted_params: Dict[str, Any],
        platform_context: List[Dict[str, Any]],
        image_aspect_ratio: str,
        referral_link: str
    ) -> WhatsAppTelegramAd:
        """Process a single headline to generate a complete WhatsApp/Telegram ad"""
        headline_text = headline_data["text"] if isinstance(headline_data, dict) else str(headline_data)
        ad_start_time = time.time()
        logger.info(f"Starting processing for ad {index+1}: {headline_text}")
        
        from tools.copy_text_generator import copy_text_generator_func
        from tools.visual_description_generator import visual_description_generator_func
        from tools.simple_image_generator import generate_simple_image
        from tools.simple_copy_refiner import finalize_copy
        from tools.overlay_text_on_image import create_branded_ad
        
        # Generate subheadline and copy text using specific extracted parameters and platform context
        copy_start = time.time()
        copy_result = copy_text_generator_func(
            product_name=product_name,
            headline=headline_text,
            extracted_params=extracted_params,
            platform_context=platform_context,  # Now includes actual platform context
            psychological_trigger="confidence"  # Fixed value
        )
        
        if not copy_result.get("success", False):
            error_msg = copy_result.get("error", "Unknown error")
            raise ValueError(f"Failed to generate copy for headline '{headline_text}': {error_msg}")
        
        sub_headline = copy_result["sub_headline"]
        copy_text = copy_result["copy_body"]
        copy_time = time.time() - copy_start
        logger.info(f"Ad {index+1}: Generated copy using {copy_result.get('psychological_elements_used', 'unknown')} approach - {copy_time:.2f}s")
        
        # Generate visual description
        visual_start = time.time()
        visual_result = visual_description_generator_func(
            product_name=product_name,
            core_concept=extracted_params['core_concept'],
            risk_as_benefit=extracted_params['risk_as_benefit'],
            competitive_advantages=extracted_params['competitive_advantages'],
            target_audience=extracted_params['target_audience_segments'],
            brand_voice=extracted_params['brand_voice'],
            headline=headline_text,
            concept_message=extracted_params['core_concept']
        )
        
        if not visual_result.get("success", False):
            error_msg = visual_result.get("error", "Unknown error")
            raise ValueError(f"Failed to generate visual description for headline '{headline_text}': {error_msg}")
        
        visual_description = visual_result["visual_description"]
        visual_time = time.time() - visual_start
        logger.info(f"Ad {index+1}: Generated visual description - {visual_time:.2f}s")
        
        # Generate image
        image_start = time.time()
        try:
            # Lower-level: Try to generate image
            # Run the async function in the thread using asyncio.run()
            image_data = asyncio.run(generate_simple_image(visual_description, image_aspect_ratio))
            if not image_data.get("success", False):
                # This triggers the fallback
                raise ValueError(image_data.get("error", "Unknown error"))
            image_url = image_data["base64"] 
        except Exception as img_err:
            import mimetypes
            # Fallback when generation fails
            logger.warning(f"Image generation failed for headline {index+1}: {img_err}, using fallback.")
            fallback_img_path = "images/Black_colour.jpg.webp"
            # Open the file in binary mode and read its content
                # Guess the image's MIME type based on its extension
            mime_type, _ = mimetypes.guess_type(fallback_img_path)
            if mime_type is None:
                # fallback default
                mime_type = 'image/png'

            with open(fallback_img_path, "rb") as image_file:
                encoded_bytes = base64.b64encode(image_file.read())
                base64_string = encoded_bytes.decode('utf-8')

            # Build the proper data URI for the frontend
            image_url = f"data:{mime_type};base64,{base64_string}"
        
        image_time = time.time() - image_start
        logger.info(f"Ad {index+1}: Generated image successfully - {image_time:.2f}s")
            
    
        # Add referral link to copy
        enhanced_copy = SimpleCopy(
            headline=headline_text,
            subHeadline=sub_headline,
            copy=copy_text
        )
        
        campaign = AdCampaign(
            campaign_brief=f"{extracted_params['core_concept']}: {extracted_params['risk_as_benefit']}",
            primary_objective="drive_sales",
            brand_tone="professional",
            target_audience="traders and potential investors"
        )

        # final_copy = generate_final_copy("confidence", campaign, enhanced_copy)
        final_copy = finalize_copy(copy_text, referral_link, "confidence", campaign, enhanced_copy)
        
        disclaimer = "Risk warning: Trading involves substantial risk and may result in loss of funds."
        
        # Create branded ad with compliance checking
        processing_start = time.time()
        branded_ad_result = create_branded_ad(
            image_url, 
            enhanced_copy.headline, 
            enhanced_copy.subHeadline, 
            disclaimer, 
            image_aspect_ratio,
            check_compliance=True,
            compliance_guidelines="internal_marketing"
        )
        final_image_url = f"data:image/png;base64,{branded_ad_result['image_base64']}"
        processing_time = time.time() - processing_start
        
        # Save the final composed image to file system for library display
        try:
            import base64
            from pathlib import Path
            from services.config_service import FILES_DIR
            from nanoid import generate
            
            # Generate unique filename for the final composed image
            file_id = generate(size=10)
            filename = f"{file_id}.png"
            file_path = Path(FILES_DIR) / filename
            
            # Decode and save the final composed image
            image_data = base64.b64decode(branded_ad_result['image_base64'])
            with open(file_path, 'wb') as f:
                f.write(image_data)
            
            # Update the display URL to point to the saved file
            final_image_url = f"./server/user_data/files/{filename}"
            logger.info(f"Ad {index+1}: Saved final composed image to {filename}")
            
        except Exception as save_err:
            logger.warning(f"Ad {index+1}: Failed to save composed image to file system: {save_err}")
            # Keep the base64 URL as fallback
            final_image_url = f"data:image/png;base64,{branded_ad_result['image_base64']}"
        
        # Create final ad with compliance information
        ad = WhatsAppTelegramAd(
            headline=enhanced_copy.headline,
            subHeadline=enhanced_copy.subHeadline,
            copy=final_copy,
            copy_text_psychological_elements_used=copy_result["psychological_elements_used"], #copy metadata
            display_img_url=final_image_url,
            original_img_url=image_url,
            visual_description=visual_description,
            visual_benefit_integration=visual_result["benefit_integration"], #visual metadata
            visual_method=visual_result["method"], #visual metadata
            visual_instant_understanding=visual_result["instant_understanding"], #visual metadata
            image_id=branded_ad_result.get('image_id'),
            compliance_result=branded_ad_result.get('compliance_result'),
            compliance_error=branded_ad_result.get('compliance_error')
        )
        
        total_ad_time = time.time() - ad_start_time
        logger.info(f"Ad {index+1}: Successfully completed - {enhanced_copy.headline} - Total: {total_ad_time:.2f}s (Copy: {copy_time:.2f}s, Visual: {visual_time:.2f}s, Image: {image_time:.2f}s, Processing: {processing_time:.2f}s)")
        return ad

# Create singleton instance
visual_ad_generation_service = VisualAdGenerationService()


