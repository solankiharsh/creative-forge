"""
Visual Ad Generation Service
Orchestrates the complete workflow for generating visual trading platform ads.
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

logger = logging.getLogger(__name__)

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
            return self._get_fallback_concepts(base_concept.target_audience)[:3]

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

# Create singleton instance
visual_ad_generation_service = VisualAdGenerationService()


