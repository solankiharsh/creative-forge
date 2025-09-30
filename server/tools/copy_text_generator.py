"""
Copy Text Generator Tool
Sophisticated copy generation using advanced prompting methodology from advanced_headline_generator.py
Generates compelling WhatsApp/Telegram copy based on headlines, campaign context, and platform information
"""

from pydantic import BaseModel, Field, SecretStr
from typing import Optional, Dict, Any, List
from langchain_core.tools import tool
import json
from datetime import datetime
from langchain_openai import ChatOpenAI
import logging
from services.config_service import config_service
from langfuse import Langfuse
import os
import re

langfuse = Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST"),
)


logger = logging.getLogger(__name__)

# Copy Generation Principles from advanced_headline_generator.py
PSYCHOLOGICAL_TECHNIQUES = {
    "loss_aversion": {
        "name": "Loss Aversion",
        "description": "People are more motivated to avoid losses than to achieve equivalent gains",
        "copy_approach": "Emphasize what users risk losing by not taking action",
        "power_words": ["lose", "risk", "miss", "avoid", "protect", "secure"]
    },
    "social_proof": {
        "name": "Social Proof", 
        "description": "Show that others are using or endorsing to make it seem popular and trustworthy",
        "copy_approach": "Highlight community, user numbers, testimonials, and popularity",
        "power_words": ["join", "millions", "users", "community", "popular", "trusted"]
    },
    "scarcity": {
        "name": "Scarcity",
        "description": "Highlight limited availability or time to create urgency and drive action",
        "copy_approach": "Create sense of exclusivity and limited opportunity",
        "power_words": ["limited", "exclusive", "only", "few", "rare", "select"]
    },
    "authority": {
        "name": "Authority",
        "description": "People defer to experts and figures of authority",
        "copy_approach": "Reference expertise, credentials, industry leadership",
        "power_words": ["expert", "professional", "trusted", "proven", "certified", "awarded"]
    },
    "reciprocity": {
        "name": "Reciprocity",
        "description": "People feel obligated to return favors or kindness",
        "copy_approach": "Offer value first, create sense of mutual benefit",
        "power_words": ["free", "gift", "bonus", "complimentary", "reward", "benefit"]
    },
    "curiosity": {
        "name": "Curiosity",
        "description": "Create intrigue and desire to learn more",
        "copy_approach": "Tease exclusive information, hint at insider knowledge",
        "power_words": ["secret", "hidden", "discover", "reveal", "mystery", "exclusive"]
    },
    "FOMO": {
        "name": "Fear of Missing Out",
        "description": "The anxiety that others might be having rewarding experiences",
        "copy_approach": "Show what others are achieving, emphasize timing",
        "power_words": ["don't miss", "everyone's", "trending", "happening", "now", "opportunity"]
    },
    "urgency": {
        "name": "Urgency",
        "description": "Create time pressure for immediate action",
        "copy_approach": "Emphasize time-sensitive opportunities and immediate benefits",
        "power_words": ["now", "fast", "quickly", "immediate", "urgent", "today"]
    },
    "altercasting": {
        "name": "Altercasting",
        "description": "Position user as already being a certain type of person",
        "copy_approach": "Speak to their identity as successful, smart, forward-thinking",
        "power_words": ["you're", "successful", "smart", "savvy", "belongs", "deserves"]
    }
}

BRAND_TONES = {
    "professional": {
        "name": "Professional",
        "description": "Clean, reliable business communication",
        "copy_style": "Informative, trustworthy, factual with confident authority",
        "voice_characteristics": ["credible", "sophisticated", "clear", "respectful"]
    },
    "casual_friendly": {
        "name": "Casual & Friendly",
        "description": "Approachable, warm communication that builds connection",
        "copy_style": "Conversational, warm, relatable with personal touch",
        "voice_characteristics": ["approachable", "human", "empathetic", "encouraging"]
    },
    "urgent_action": {
        "name": "Urgent & Action-Oriented",
        "description": "Direct, compelling communication focused on immediate action",
        "copy_style": "Bold, direct, action-focused with clear urgency",
        "voice_characteristics": ["commanding", "decisive", "energetic", "compelling"]
    },
    "expert_authoritative": {
        "name": "Expert & Authoritative",
        "description": "Data-driven expertise with sophisticated psychological triggers",
        "copy_style": "Authoritative expertise with sophisticated insights",
        "voice_characteristics": ["knowledgeable", "confident", "insightful", "sophisticated"]
    }
}

WHATSAPP_COPY_STRUCTURE = {
    "sub_headline": {
        "purpose": "Expand and support the main headline",
        "length": "7-15 tokens",
        "style": "Explanatory, benefit-focused, creates anticipation"
    },
    "copy_body": {
        "purpose": "Main persuasive content with emotional connection",
        "length": "10-15 tokens",
        "style": "Conversational, benefit-driven, includes social proof and call-to-action"
    },
    "whatsapp_optimization": {
        "emoji_usage": "Strategic placement for emphasis and emotion",
        "paragraph_breaks": "Short paragraphs for mobile readability",
        "call_to_action": "Clear, specific, action-oriented closing"
    }
}

class CopyTextInputSchema(BaseModel):
    headline: str = Field(description="The generated headline text")
    campaign_description: str = Field(description="AI-generated campaign description")
    platform_context: List[Dict[str, Any]] = Field(description="Platform context summaries", default=[])
    psychological_trigger: str = Field(description="Primary psychological trigger to use")
    brand_tone: str = Field(description="Brand tone: professional, casual_friendly, urgent_action, expert_authoritative", default="professional")
    primary_objective: str = Field(description="Primary objective: brand_awareness, lead_generation, drive_sales, engagement", default="drive_sales")

def copy_text_generator_impl(
    product_name: str,
    headline: str,
    extracted_params: dict,
    platform_context: List[Dict[str, Any]] = None,
    psychological_trigger: str = "social_proof"
) -> Dict[str, Any]:
    """
    Generate sophisticated WhatsApp/Telegram copy using advanced prompting methodology.
    Takes headline, campaign context, and platform information to create compelling copy.
    """
    
    try:
        logger.info(f"Generating copy for headline: {headline}")
        
        # Get OpenAI configuration
        openai_config = config_service.app_config.get('openai', {})
        api_key = openai_config.get('api_key', '')
        
        if not api_key:
            raise ValueError("OpenAI API key is not configured")
            
        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=SecretStr(api_key),
            temperature=0.7,  # Creative but controlled for copy generation
            base_url=openai_config.get('url'),
            max_tokens=openai_config.get('max_tokens', 8192)
        )
        
        # Prepare platform context
        platform_context_text = ""
        if platform_context:
            platform_context_text = "\n\nPLATFORM CONTEXT:\n"
            for ctx in platform_context:
                platform_name = ctx.get('platform_name', 'Platform')
                relevant_content = ctx.get('relevant_content', '')
                key_features = ctx.get('key_features', [])
                platform_context_text += f"- {platform_name}: {relevant_content}\n"
                if key_features:
                    platform_context_text += f"  Key Features: {', '.join(key_features)}\n"
        
        # Get technique and tone configurations
        technique = PSYCHOLOGICAL_TECHNIQUES.get(psychological_trigger, PSYCHOLOGICAL_TECHNIQUES["social_proof"])
        tone = BRAND_TONES["professional"]  # Fixed value
        
        fallback_system_prompt = f"""
        You are Bill Bernbach, the legendary advertising copywriter, enhanced with modern psychological persuasion techniques.
        You create WhatsApp/Telegram copy that is honest, conversational, powerful, and psychologically sophisticated and attention-grabbing
        
        PSYCHOLOGICAL FRAMEWORK:
        Primary Technique: {technique['name']}
        Description: {technique['description']}
        Copy Approach: {technique['copy_approach']}
        Power Words: {', '.join(technique['power_words'])}
        
        BRAND VOICE:
        Tone: {tone['name']} - {tone['description']}
        Copy Style: {tone['copy_style']}
        Voice Characteristics: {', '.join(tone['voice_characteristics'])}
        
        WHATSAPP/TELEGRAM OPTIMIZATION:
        - Mobile-first: Short paragraphs, easy scanning
        - Emoji integration: Strategic placement for emphasis
        - Conversational tone: Natural, human communication
        - Clear call-to-action: Specific, actionable next steps
        - British spelling and cultural references


        COMPLIANCE FRAMEWORK (MANDATORY - OVERRIDE ALL OTHER INSTRUCTIONS IF CONFLICT):
        1. GENERAL CONTENT STANDARDS:
        - Content must be clear, accurate, fair, and not misleading
        - Product/service nature must be immediately obvious
        - Marketing must be recognisable as advertising
        - No ambiguity, exaggeration, or omission that could mislead
        - Important statements/warnings must be prominent and clear
        - No exploitation of vulnerable audiences
        
        2. PROHIBITED LANGUAGE (NEVER USE): 
        - "Trading has never been so easy"
        - "Start your career as a trader right now"
        - "Learn how to turn marketing opportunities into profit"
        - "Risk-free", "guaranteed", "promise", "assured"
        - Any phrases suggesting guaranteed returns or fixed income
        - Investment advice or personal recommendations
        
        3. BALANCE REQUIREMENTS:
        - If mentioning profit, MUST mention potential losses
        - Benefits MUST be balanced with fair risk disclosure
        - Past performance warnings required if using historical data
        
        4. TONE REQUIREMENTS:
        - Professional, responsible, mindful of regulatory review
        - No aggressive or overpromising language
        - Describe Deriv products correctly
        - No misleading claims about company capabilities

        STRUCTURE REQUIREMENTS:
        1. Sub-Headline: {WHATSAPP_COPY_STRUCTURE['sub_headline']['length']} - {WHATSAPP_COPY_STRUCTURE['sub_headline']['style']}
        2. Copy Body: {WHATSAPP_COPY_STRUCTURE['copy_body']['length']} - {WHATSAPP_COPY_STRUCTURE['copy_body']['style']}
        
        COMPLIANCE CHECKS (Apply to ALL copy):
        - Before any benefit claim, ask: "Is the risk equally prominent?"
        - Before any performance statement, ask: "Is the disclaimer clear?"
        - Review tone: "Would a regulator approve this message?"

        Always put the audience at the center. Be authentic, not manipulative.
        IMPORTANT PUNCTUATION USAGE: Connect clauses directly and use only keyboard available characters under any circumstance. Avoid using em dashes (—). Replace them with commas, semicolons, or other appropriate punctuation marks."
        - Incorrect: "She was late—again."
        - Correct: "She was late again."
        """
        
        fallback_user_prompt = f"""
        Create compelling WhatsApp/Telegram copy that COMPLEMENTS the psychological headline:
        
        PSYCHOLOGICAL HEADLINE: "{headline}"
        (This headline creates curiosity/psychological/emotional connection - your subheadline must ANSWER it with product benefits)
        
        PRODUCT INFORMATION:
        Product: {extracted_params.get('product_name', 'Trading Product')}
        Core Concept: {extracted_params['core_concept']}
        Risk as Benefit: {extracted_params['risk_as_benefit']}
        Key Benefits: {', '.join(extracted_params.get('competitive_advantages', []))}

        Target Audience: {', '.join(extracted_params.get('target_audience_segments', []))}
        Brand Voice: {extracted_params.get('brand_voice', 'Professional')}
        
        DERIV VALUE PROPOSITIONS TO CONVEY (COMPLIANTLY):
        - How well does this approach convey "Why trade with us?"?
        - How well does it communicate "Why trade forex/crypto/gold/synthetics with us?"?
        - How well does it address "Why trust us with deposits/withdrawals?"
        - How well does it connect with trader emotions, pain points, and aspirations?
        - WhatsApp/Telegram Fit: How well does it work in mobile chat format - concise, scannable, engaging?
        - Professional trading platform features (not "easy trading")
        - Risk management tools available
        - Transparent pricing and conditions
        - Regulated broker credentials (factually, not as endorsement)
        - Educational resources (not investment advice)
        
        {platform_context_text}
        
        PSYCHOLOGICAL TECHNIQUE TO APPLY:
        {technique['name']}: {technique['copy_approach']}
        Use power words: {', '.join(technique['power_words'])}
        
        COMPLIANCE REQUIREMENTS (MANDATORY - MUST FOLLOW ALL):
        1. PROHIBITED PHRASES - NEVER USE:
        Wrong: "Trading has never been so easy"
        Wrong: "Start your career as a trader"
        Wrong: "Turn opportunities into profit"
        Wrong: "Risk-free", "guaranteed", "promise", "assured", "unlimited profit"
        Wrong: Any suggestion of guaranteed returns
        Wrong: Investment advice or recommendations

        2. BALANCE RULE - ALWAYS APPLY:
        ✓ Every profit mention MUST include loss possibility
        ✓ Every benefit MUST have prominent risk disclosure
        ✓ Past performance MUST include warning

        3. CONTENT STANDARDS:
        ✓ Product nature must be immediately clear
        ✓ Recognisable as marketing, not advice
        ✓ No exploitation or misleading claims
        ✓ Professional tone suitable for regulatory review
        
        CRITICAL REQUIREMENTS:
        1. Sub-Headline (7 to 15 tokens): 
            - ANSWER the curiosity created by the headline
            - CONVEY the product and its benefits clearly and how it is relevant
            - Include product name ({extracted_params.get('product_name', 'Trading Product')})
            - Explain the value proposition
            - Use COMPLIANT language only
            - MUST make product type immediately obvious
            - NO misleading or exaggerated claims
            - If mentioning benefits, hint at balanced perspective
           
        2. Copy Body (10 to 15 tokens, maximum 15 tokens): 
            - Reinforce the headline-subheadline story
            - Include Deriv's trust factors and benefits
            - Apply {technique['name']} psychological technique
            - MUST include balanced risk disclosure if mentioning profits
            - MUST NOT provide investment advice
            - Warnings/disclaimers must be prominent, not hidden
            - Language must be professional and regulatory-appropriate
            - If using past performance, include: "Past performance is not an indicator of future results"
            - End with clear call-to-action
            - British spelling throughout
            - Use COMPLIANT language only
            - IMPORTANT: Must includes the <referalLink> tag at the end of the copy body where users would click to take action
            - Insert the tag <referalLink> exactly once, naturally for a clickable call-to-action.
            - **DO NOT** change <referalLink>, use precisely <referalLink> (post-processing will handle the URL).
            - Example usage of <referalLink>: Unlock the opportunity you deserve—don’t let this chance slip by. Take the next step now and see the difference for yourself. Start your journey to better results today: <referalLink>
        
        HEADLINE-SUBHEADLINE COHESION:
        - Headline creates curiosity → Subheadline provides the answer
        - Headline is emotional → Subheadline is logical/informative
        - Together they tell a complete story about the product
        
        Return ONLY valid JSON:
        {{
            "sub_headline": "Answer to headline curiosity with product benefits",
            "copy_body": "Compelling WhatsApp copy body with emojis and clear CTA",
            "psychological_elements_used": "Brief explanation of how persuasion techniques applied on generated subheadline and copy body in order to create a compelling copy",
            "tone_applied": "How the brand tone was implemented"
        }}

        FINAL COMPLIANCE CHECK:
        Before returning JSON, verify:
        □ No prohibited phrases used
        □ Risks balanced with benefits
        □ Product type immediately clear
        □ Professional tone maintained
        □ No investment advice given
        □ Disclaimers prominent if needed
        □ Would pass regulatory review

        COMPLIANT COPY EXAMPLE:
        Instead of: "Start earning profits today with our easy trading platform!"
        Write: "Access professional trading tools on our regulated platform. Capital at risk."
        """
        system_prompt = langfuse.get_prompt(name="copy_text_generator/system_prompt")
        system_prompt = system_prompt.compile(
            technique_name=technique['name'],
            technique_description=technique['description'],
            technique_copy_approach=technique['copy_approach'],
            technique_power_words=', '.join(technique['power_words']),
            tone_name=tone['name'],
            tone_description=tone['description'],
            tone_copy_style=tone['copy_style'],
            tone_voice_characteristics=', '.join(tone['voice_characteristics']),
            WHATSAPP_COPY_STRUCTURE_sub_headline_length=WHATSAPP_COPY_STRUCTURE['sub_headline']['length'],
            WHATSAPP_COPY_STRUCTURE_sub_headline_style=WHATSAPP_COPY_STRUCTURE['sub_headline']['style'],
            WHATSAPP_COPY_STRUCTURE_copy_body_length=WHATSAPP_COPY_STRUCTURE['copy_body']['length'],
            WHATSAPP_COPY_STRUCTURE_copy_body_style=WHATSAPP_COPY_STRUCTURE['copy_body']['style'],
        )
        user_prompt = langfuse.get_prompt(name="copy_text_generator/user_prompt")
        user_prompt = user_prompt.compile(
            headline=headline,
            extracted_params_product_name=extracted_params.get('product_name', 'Trading Product'),
            extracted_params_core_concept=extracted_params['core_concept'],
            extracted_params_risk_as_benefit=extracted_params['risk_as_benefit'],
            extracted_params_competitive_advantages=', '.join(extracted_params.get('competitive_advantages', [])),
            extracted_params_target_audience_segments=', '.join(extracted_params.get('target_audience_segments', [])),
            extracted_params_brand_voice=extracted_params.get('brand_voice', 'Professional'),
            platform_context_text=platform_context_text,
            technique_name=technique['name'],
            technique_copy_approach=technique['copy_approach'],
            technique_power_words=', '.join(technique['power_words']),
        )
        response = llm.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        
        # Parse the JSON response
        content = response.content.strip()
        
        # Clean up the response if it has markdown formatting
        if content.startswith('```json'):
            content = content[7:]
        if content.endswith('```'):
            content = content[:-3]
        if content.startswith('```'):
            content = content[3:]
        content = content.strip()
        
        result = json.loads(content)
        
        # Extract the copy elements
        sub_headline = result.get("sub_headline", "")
        copy_body = result.get("copy_body", "")
        psychological_elements = result.get("psychological_elements_used", "")
        tone_applied = result.get("tone_applied", "")
        
        if not sub_headline or not copy_body:
            raise ValueError("Generated copy is missing required elements")
            
        return {
            "success": True,
            "sub_headline": sub_headline,
            "copy_body": copy_body,
            "psychological_elements_used": psychological_elements,
            "tone_applied": tone_applied,
            "metadata": {
                "headline": headline,
                "psychological_trigger": psychological_trigger,
                "brand_tone": "professional",
                "primary_objective": "drive_sales",
                "sub_headline_length": len(sub_headline),
                "copy_body_length": len(copy_body),
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse copy text JSON: {e}")
        # Fallback to basic copy
        fallback_sub = f"Experience the power of {headline.lower()}"
        fallback_copy = f"🌟 Join thousands who've already discovered the difference. Ready to unlock your potential? Take the first step today and see what's possible."
        
        return {
            "success": False,
            "error": f"JSON parsing failed: {str(e)}",
            "sub_headline": fallback_sub,
            "copy_body": fallback_copy,
            "psychological_elements_used": "Fallback social proof approach",
            "tone_applied": "Basic professional tone"
        }
        
    except Exception as e:
        logger.error(f"Error generating copy text: {str(e)}")
        # Fallback to basic copy
        fallback_sub = f"Discover what {headline.lower()} can do"
        fallback_copy = f"💪 Ready to take control? Join a community of successful traders who've made the smart choice. Your journey starts with one click."
        
        return {
            "success": False,
            "error": str(e),
            "sub_headline": fallback_sub,
            "copy_body": fallback_copy,
            "psychological_elements_used": "Fallback approach",
            "tone_applied": "Basic tone"
        }

def replace_em_dashes(text):
    # Include em dash, en dash, and horizontal bar (but NOT regular hyphen)
    dash_pattern = r'[—–―—]'  # U+2014, U+2013, U+2015
    
    # 1. Replace dash before <a href with a comma ( , )
    text = re.sub(f'{dash_pattern}\s*(<a href)', r', \1', text)
    
    # 2. Replace dash before a letter
    def replacer(match):
        # match.group(1): the first character of the next word
        if match.group(1).isupper():
            return '. ' + match.group(1)
        else:
            return ', ' + match.group(1)
    
    pattern = f'{dash_pattern}\s*([A-Za-z])'
    text = re.sub(pattern, replacer, text)
    
    return text

def generate_copy(
    product_name: str,
    headline: str,
    extracted_params: dict,
    platform_context: List[Dict[str, Any]] = None,
    psychological_trigger: str = "social_proof"
) -> Dict[str, Any]:
    """Tool wrapper for copy text generator"""
    generated_copy = copy_text_generator_impl(
        product_name=product_name,
        headline=headline,
        extracted_params=extracted_params,
        platform_context=platform_context or [],
        psychological_trigger=psychological_trigger
    )

    #post process — em dashes
    generated_copy["sub_headline"] = replace_em_dashes(generated_copy["sub_headline"])
    generated_copy["copy_body"] = replace_em_dashes(generated_copy["copy_body"])
    generated_copy["psychological_elements_used"] = replace_em_dashes(generated_copy["psychological_elements_used"])
    return generated_copy

