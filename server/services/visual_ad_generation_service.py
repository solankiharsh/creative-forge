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
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime

from services.claude_service import claude_service
from services.tool_service import tool_service
from services.document_service import document_service
from services.compliance_service import compliance_service
from tools.utils.image_generation_core import generate_image_with_provider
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
    image_url: str
    visual_description: str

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


    async def generate_simple_rag_based_whatsap_telegram_ads(
        self,
        product_name: str,
        referal_link: str,
    ) -> List[WhatsAppTelegramAd]:
        """
        Complete workflow for generating visual trading platform ads
        """
        try:
            #Step 1: Retrieve product document
            from tools.simple_platform_rag import get_product_document
            product_doc = get_product_document(product_name)
            
            # Step 2: Generate ad campaign strategy
            from tools.simple_campaign_strategy_generator import generate_campaign
            campaign = generate_campaign(product_name, product_doc)
            
            # Step 3: Retrieve extra context from platform
            from tools.simple_platform_rag import assess_and_retrieve_platform_context
            assessment, platform_summaries = assess_and_retrieve_platform_context(campaign)

            # Step 4: Analyze Campaign Brief to get psychology technique
            from tools.simple_psy_hook_analyzer import analyze_campaign_psychology
            psychology_technique = analyze_campaign_psychology(campaign.campaign_brief, platform_summaries)

            # Generate Product-Aware Headlines first
            from tools.product_aware_headline_generator import product_aware_headline_generator_impl
            
            # Create campaign description for headline generation
            headline_campaign_description = f"""
            Product: {product_name}
            Campaign Brief: {campaign.campaign_brief}
            Psychology Technique: {psychology_technique}
            Primary Objective: {campaign.primary_objective}
            Brand Tone: {campaign.brand_tone}
            Target Audience: {campaign.target_audience}
            """
            
            # Generate product-aware headlines
            headlines_result = product_aware_headline_generator_impl(
                product_name=product_name,
                campaign_description=headline_campaign_description,
                primary_objective=campaign.primary_objective,
                brand_tone=campaign.brand_tone,
                use_tree_of_thoughts=True
            )
            
            # Extract headlines or use fallback
            if headlines_result.get("success", False):
                generated_headlines = headlines_result.get("headlines", [])[:3]  # Use top 3
            else:
                logger.warning("Product-aware headline generation failed, using fallback headlines")
                generated_headlines = [
                    {"text": f"{product_name}: Start trading today", "char_count": len(f"{product_name}: Start trading today")},
                    {"text": f"Join {product_name} now", "char_count": len(f"Join {product_name} now")},
                    {"text": f"Trade with {product_name}", "char_count": len(f"Trade with {product_name}")}
                ]
            
            # Generate supporting copy for each headline
            from tools.simple_psy_copy_generator import generate_simple_copy_with_context
            base_copies = generate_simple_copy_with_context(psychology_technique, campaign, product_doc, platform_summaries)
            
            whatsapp_telegram_ads = list()
            
            # Create ads using product-aware headlines with supporting copy
            for i, headline_data in enumerate(generated_headlines):
                headline_text = headline_data["text"] if isinstance(headline_data, dict) else str(headline_data)
                
                # Use base copy structure but replace headline with product-aware one
                base_copy = base_copies[i % len(base_copies)] if base_copies else None
                
                if base_copy:
                    # Create enhanced copy with product-aware headline
                    copy = SimpleCopy(
                        headline=headline_text,
                        subHeadline=base_copy.subHeadline,
                        copy=base_copy.copy
                    )
                else:
                    # Fallback copy structure
                    copy = SimpleCopy(
                        headline=headline_text,
                        subHeadline=f"Professional {product_name} trading",
                        copy=f"Start your {product_name} trading journey today with expert guidance and advanced tools."
                    )

                # Generate Visual Description
                from tools.simple_visual_description_generator import generate_visual_description
                visual_description = generate_visual_description(psychology_technique, campaign, copy)

                # Generate Image
                from tools.simple_image_generator import generate_simple_image
                image_data = await generate_simple_image(visual_description, "16:9")
                if image_data["success"]:
                    image_url = image_data["base64"]
                else:
                    image_path = "images/premium_photo-1688821126516-aad66aa5510d.jpeg"
                    with open(image_path, "rb") as image_file:
                        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                        image_url = f"data:image/jpeg;base64,{encoded_string}"

                # Generate Final Copy (refine copy)
                from tools.simple_copy_refiner import generate_final_copy, finalize_copy
                final_copy = generate_final_copy(psychology_technique, campaign, copy)
                final_copy = finalize_copy(final_copy, referal_link)

                # Overlay Text on Image
                try:
                    from tools.overlay_text_on_image import create_branded_ad
                    deriv_badge_path = "images/powered_by_deriv_watermark.webp"
                    faded_background_path = "images/white-top.png"
                    headline = copy.headline
                    subheadline = copy.subHeadline
                    diclaimer = "Risk warning: Trading involves substantial risk and may result in loss of funds."
                    
                    logger.info(f"Creating branded ad with overlay components")
                    logger.info(f"Input image type: {type(image_url)}")
                    logger.info(f"Badge path: {deriv_badge_path}")
                    logger.info(f"Background path: {faded_background_path}")
                    
                    final_ad_image_base64 = create_branded_ad(image_url, deriv_badge_path, faded_background_path, headline, subheadline, diclaimer)
                    
                    logger.info(f"Overlay completed successfully. Result length: {len(final_ad_image_base64)}")
                    # Format as data URI for frontend consumption
                    final_image_url = f"data:image/png;base64,{final_ad_image_base64}"
                    
                except Exception as overlay_error:
                    logger.error(f"Failed to create branded ad with overlays: {overlay_error}")
                    logger.info("Falling back to original image without overlays")
                    # Use the original image if overlay fails
                    final_image_url = image_url

                ad = WhatsAppTelegramAd(
                    headline=copy.headline,
                    subHeadline=copy.subHeadline,
                    copy=final_copy,
                    image_url=final_image_url,
                    visual_description=visual_description
                )
                whatsapp_telegram_ads.append(ad)

            
            
            return whatsapp_telegram_ads
            
        except Exception as e:
            logger.error(f"Error in visual ad generation workflow: {e}")
            raise

    async def generate_enhanced_simple_rag_based_whatsap_telegram_ads(
        self,
        product_name: str,
        referral_link: str,
        brand_tone: str = "professional",
        primary_objective: str = "drive_sales",
        num_concepts: int = 1,
        num_ads_per_concept: int = 3,
        image_aspect_ratio: str = "16:9",
        synthesis_approach: str = "3-layer"
    ) -> List[WhatsAppTelegramAd]:
        """
        ENHANCED workflow for generating premium visual trading platform ads using:
        - AI Campaign Description Generator (based on product docs)
        - Big Ideas Generator (Apple/Nike caliber concepts)
        - Advanced Headline Generator (Tree of Thoughts methodology)
        - Platform Context Assessment (extra context retrieval)
        - Sophisticated Copy Text Generator (using advanced psychological techniques)
        - Visual Description Generator (using master.py Whipple methodology)
        """
        try:
            logger.info(f"Starting ENHANCED ad generation with sophisticated copy for {product_name}")
            
            # Step 1: Retrieve product document (unchanged)
            from tools.simple_platform_rag import get_product_document
            product_doc = get_product_document(product_name)
            logger.info("Step 1: Product document retrieved")
            
            # Step 2: AI-Generated Campaign Description
            from tools.campaign_description_generator import campaign_description_generator_func
            
            campaign_result = campaign_description_generator_func(
                product_name=product_name,
                product_document=product_doc,
                target_platform="WhatsApp/Telegram",
                campaign_goal="user acquisition and engagement"
            )
            
            if not campaign_result.get("success", False):
                logger.warning("Campaign description generation failed, using fallback")
                ai_campaign_description = f"Strategic WhatsApp/Telegram campaign for {product_name} focused on user acquisition through compelling social media engagement and platform capabilities."
            else:
                ai_campaign_description = campaign_result["campaign_description"]
                
            logger.info(f"Step 2: AI campaign description generated ({len(ai_campaign_description)} chars)")
            
            # Step 3: Big Ideas Generation using AI campaign description
            from tools.big_ideas_generator import big_ideas_generator_func
            
            big_ideas_result = big_ideas_generator_func(
                campaign_description=ai_campaign_description,
                target_audience="traders and potential investors",
                brand_tone=brand_tone,
                primary_objective=primary_objective,
                num_ideas=max(num_concepts, 1),
                synthesis_approach=synthesis_approach
            )
            
            if not big_ideas_result.get("success", False):
                raise ValueError(f"Big ideas generation failed: {big_ideas_result.get('error', 'Unknown error')}")
                
            big_ideas = big_ideas_result["big_ideas"]
            concept_card = big_ideas_result["metadata"]["concept_card"]
            logger.info(f"Step 3: Generated {len(big_ideas)} big ideas from AI campaign description")
            
            # Step 4: Platform Context Assessment (RESTORED)
            # Create AdCampaign from big idea for platform context compatibility
            selected_big_idea = big_ideas[0]  # Use the first/best big idea
            
            enhanced_campaign = AdCampaign(
                campaign_brief=f"{selected_big_idea['concept']}: {selected_big_idea['message']}",
                primary_objective=primary_objective,
                brand_tone=brand_tone,
                target_audience="traders and potential investors"
            )
            
            from tools.simple_platform_rag import assess_and_retrieve_platform_context
            assessment, platform_summaries = assess_and_retrieve_platform_context(enhanced_campaign)
            logger.info(f"Step 4: Platform context assessed and retrieved ({len(platform_summaries)} platforms)")
            
            # Convert platform summaries for copy generator
            platform_context_for_copy = []
            if platform_summaries:
                for summary in platform_summaries:
                    platform_context_for_copy.append({
                        "platform_name": summary.platform_name,
                        "relevant_content": summary.relevant_content,
                        "key_features": summary.key_features
                    })
            
            whatsapp_telegram_ads = []
            
            # Step 5: Generate premium ads for each big idea
            for i, big_idea in enumerate(big_ideas):
                logger.info(f"Processing big idea {i+1}: {big_idea['concept']}")
                
                # Step 5a: Generate AI-powered product-aware headlines
                from tools.product_aware_headline_generator import product_aware_headline_generator_impl
                
                # Construct enhanced campaign description for headline generation
                headline_campaign_description = f"""
                Big Idea Concept: {big_idea['concept']}
                Core Message: {big_idea['message']}
                Emotional Impact: {big_idea['emotional_impact']}
                Psychological Trigger: {big_idea['psychological_trigger']}
                Stylistic Voice: {big_idea['stylistic_voice']}
                Primary Objective: {primary_objective}
                Brand Tone: {brand_tone}
                """
                
                try:
                    # Use the improved AI-powered product-aware headline generator
                    headlines_result = product_aware_headline_generator_impl(
                        product_name=product_name,
                        campaign_description=headline_campaign_description,
                        primary_objective=primary_objective,
                        brand_tone=brand_tone,
                        use_tree_of_thoughts=True
                    )
                    
                    if headlines_result.get("success", False):
                        headlines = headlines_result.get("headlines", [])[:num_ads_per_concept]  # Use specified number of headlines per concept
                        logger.info(f"Generated {len(headlines)} AI-powered product-aware headlines for idea {i+1}")
                    else:
                        raise ValueError(f"Product-aware headline generation failed: {headlines_result.get('error', 'Unknown error')}")
                        
                except Exception as e:
                    logger.warning(f"AI-powered headline generation failed for idea {i+1}: {e}, using fallback")
                    # Fallback to simple product-focused headlines (generate specified number)
                    headlines = []
                    for j in range(num_ads_per_concept):
                        fallback_headline = f"{product_name}: {big_idea['concept']}"
                        if j > 0:
                            fallback_headline += f" (Version {j+1})"
                        headlines.append({
                            "text": fallback_headline,
                            "char_count": len(fallback_headline),
                            "compliance": "fallback_generated"
                        })
                
                # Step 5b: Generate sophisticated copy for each headline (ENHANCED)
                for j, headline_data in enumerate(headlines):
                    headline_text = headline_data["text"] if isinstance(headline_data, dict) else str(headline_data)
                    
                    # Generate sophisticated copy using new tool
                    from tools.copy_text_generator import copy_text_generator_func
                    
                    copy_result = copy_text_generator_func(
                        headline=headline_text,
                        campaign_description=ai_campaign_description,
                        platform_context=platform_context_for_copy,
                        psychological_trigger=big_idea['psychological_trigger'],
                        brand_tone=brand_tone,
                        primary_objective=primary_objective
                    )
                    
                    if not copy_result.get("success", False):
                        logger.warning(f"Copy generation failed for headline {j+1}, using fallback")
                        sub_headline = f"Experience {big_idea['concept']} today"
                        copy_text = f"🌟 {big_idea['message']} Join thousands who've discovered the difference. Ready to start your journey?"
                    else:
                        sub_headline = copy_result["sub_headline"]
                        copy_text = copy_result["copy_body"]
                        logger.info(f"Generated copy using {copy_result.get('psychological_elements_used', 'unknown')} approach")
                    
                    # Create SimpleCopy object for compatibility
                    enhanced_copy = SimpleCopy(
                        headline=headline_text,
                        subHeadline=sub_headline,
                        copy=copy_text
                    )
                    
                    # Step 5c: Generate visual description using Whipple methodology
                    from tools.visual_description_generator import visual_description_generator_func
                    
                    visual_result = visual_description_generator_func(
                        concept=big_idea['concept'],
                        headline=headline_text,
                        concept_message=big_idea['message'],
                        emotional_impact=big_idea['emotional_impact']
                    )
                    
                    if not visual_result.get("success", False):
                        logger.warning(f"Visual description generation failed, using fallback")
                        visual_description = big_idea.get('visual_concept', f'Professional scene depicting {big_idea["concept"]} with modern aesthetic and coral-red accent.')
                    else:
                        visual_description = visual_result["visual_description"]
                    
                    logger.info(f"Generated visual using method: {visual_result.get('method', 'Fallback')}")
                    
                    # Step 5d: Generate image with specified aspect ratio
                    from tools.simple_image_generator import generate_simple_image
                    image_data = await generate_simple_image(visual_description, image_aspect_ratio)
                    if image_data["success"]:
                        image_url = image_data["base64"]
                    else:
                        image_path = "images/premium_photo-1688821126516-aad66aa5510d.jpeg"
                        with open(image_path, "rb") as image_file:
                            encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                            image_url = f"data:image/jpeg;base64,{encoded_string}"
                    
                    # Step 5e: Add referral link to copy
                    from tools.simple_copy_refiner import generate_final_copy, finalize_copy
                    campaign = AdCampaign(
                        campaign_brief = f"{big_idea['concept']}: {big_idea['message']}",
                        primary_objective = primary_objective,
                        brand_tone = brand_tone,
                        target_audience ="traders and potential investors"
                    )

                    final_copy = generate_final_copy(big_idea['psychological_trigger'], campaign, enhanced_copy)
                    final_copy = finalize_copy(final_copy, referral_link)

                    # final_copy = copy_text
                    # if referral_link:
                    #     if not final_copy.endswith('.') and not final_copy.endswith('!') and not final_copy.endswith('?'):
                    #         final_copy += "."
                    #     final_copy += f"\n\n👉 Get started: {referral_link}"
                    
                    # Step 5f: Create branded ad with overlay (same as original)
                    try:
                        from tools.overlay_text_on_image import create_branded_ad
                        deriv_badge_path = "images/deriv-wordmark horizontal-25 years-english.png"
                        faded_background_path = "images/white-top.png"
                        disclaimer = "Risk warning: Trading involves substantial risk and may result in loss of funds."
                        
                        final_ad_image_base64 = create_branded_ad(
                            image_url, deriv_badge_path, faded_background_path, 
                            enhanced_copy.headline, enhanced_copy.subHeadline, disclaimer
                        )
                        final_image_url = f"data:image/png;base64,{final_ad_image_base64}"
                        
                    except Exception as overlay_error:
                        logger.error(f"Failed to create branded ad with overlays: {overlay_error}")
                        final_image_url = image_url
                    
                    # Create premium WhatsApp/Telegram ad
                    ad = WhatsAppTelegramAd(
                        headline=enhanced_copy.headline,
                        subHeadline=enhanced_copy.subHeadline,
                        copy=final_copy,
                        image_url=final_image_url,
                        visual_description=visual_description
                    )
                    whatsapp_telegram_ads.append(ad)
                    
                    logger.info(f"Generated ENHANCED premium ad {len(whatsapp_telegram_ads)}: {enhanced_copy.headline}")
            
            logger.info(f"ENHANCED ad generation completed: {len(whatsapp_telegram_ads)} premium ads with sophisticated copy generated")
            return whatsapp_telegram_ads
            
        except Exception as e:
            logger.error(f"Error in ENHANCED visual ad generation workflow: {e}")
            raise

# Create singleton instance
visual_ad_generation_service = VisualAdGenerationService()


