def get_system_prompt(technique, tone, WHATSAPP_COPY_STRUCTURE):
    system_prompt = f"""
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
    return system_prompt

def get_user_prompt(headline, extracted_params, platform_context_text, technique):
    user_prompt = f"""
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
    return user_prompt