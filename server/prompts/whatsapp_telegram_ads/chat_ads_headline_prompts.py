def get_propose_creative_branches_prompt(extracted_params: dict):
    prompt = f"""
    <objective>
    Generate 5 distinct COMPLIANT headline approaches for: {extracted_params['core_concept']}
    Focus on education, information, and platform features while maintaining compliance with financial marketing regulations.
    Headlines must clearly indicate this is about trading (with inherent risks).
    </objective>

    <context>
    Product: {extracted_params.get('product_name', 'Trading Product')}
    Core Concept: {extracted_params['core_concept']}
    Key Benefits: {', '.join(extracted_params.get('competitive_advantages', []))}
    Risk as Benefit: {extracted_params.get('risk_as_benefit', '')}
    Target Audience: {', '.join(extracted_params.get('target_audience_segments', []))}
    Platform: WhatsApp/Telegram ads for trading products
    </context>

    <compliance_requirements>
    - Content must be clear, accurate, fair, and not misleading to promise infinite or guaranteed profits, wins or wealth
    - No guaranteed or exaggerated claims of infinite wealth, returns, promises of profit
    - Balance any mention of benefits with relevant risks
    - Use professional, responsible tone
    - Focus on education and information, not promises
    - Avoid aggressive, overpromising language
    - Headlines should make the trading nature obvious
    </compliance_requirements>
    
    <psychological_approach>
    Analyze the core concept "{extracted_params['core_concept']}" and determine which compliant engagement approaches would be most effective.

    Consider these COMPLIANT approaches based on the concept's nature:
    - If it's about RISK/SECURITY → Focus on education: "Understanding market risks", "Informed decision-making"
    - If it's about OPPORTUNITY/PROFIT → Focus on learning: "Explore trading strategies", "Market analysis skills"
    - If it's about TRENDS/MARKET → Focus on information: "Market insights", "Trading knowledge"
    - If it's about EXCLUSIVE/PREMIUM → Focus on features: "Advanced tools", "Professional features"
    - If it's about EDUCATION/SKILLS → Focus on development: "Develop your understanding", "Build knowledge"

    Choose approaches that educate and inform rather than promise outcomes.
    </psychological_approach>

    <task>
    Propose 5 DIFFERENT psychological hook archetype branches:

    Branch 1: Question Hook - Use direct questions that create curiosity
    Branch 2: Statement Hook - Make educational statements about trading knowledge
    Branch 3: Challenge Hook - Address knowledge gaps in mastering trading
    Branch 4: Emotional Hook - Connect with desires, fears, and aspirations
    Branch 5: Curiosity Hook - Create curiosity about trading education secrets, techniques, and market analysis

    Return ONLY valid JSON:
    {{
        "branches": [
            {{
                "id": "b1",
                "approach": "Question Hook",
                "hook_pattern": "What if...?/How can...?/Why don't...?/What's the secret...?",
                "psychological_trigger": "curiosity",
                "voice": "intriguing",
                "direction": "Use direct questions that create curiosity",
                "sample_headline": "What if you could turn volatility into profit?"
            }},
            {{
                "id": "b2",
                "approach": "Statement Hook",
                "hook_pattern": "The secret to.../Some traders never.../The difference between.../The way to...",
                "psychological_trigger": "intrigue",
                "voice": "authoritative",
                "direction": "Make bold, intriguing statements",
                "sample_headline": "Understanding risk management in volatile markets"
            }},
            {{
                "id": "b3",
                "approach": "Challenge Hook",
                "hook_pattern": "Stop.../Don't settle.../Your current.../Why are you...",
                "psychological_trigger": "dissatisfaction",
                "voice": "direct",
                "direction": "Address current limitations and frustrations",
                "sample_headline": "Stop letting market swings control your emotions"
            }},
            {{
                "id": "b4",
                "approach": "Emotional Hook",
                "hook_pattern": "Learn about.../Understand.../Discover how markets...",
                "psychological_trigger": "desire",
                "voice": "inspiring",
                "direction": "Connect with desires, fears, and aspirations",
                "sample_headline": "Finally, a way to navigate any market"
            }},
            {{
                "id": "b5",
                "approach": "Curiosity Hook",
                "hook_pattern": "What pros know.../The strategy that.../What's the difference.../The secret...",
                "psychological_trigger": "exclusivity",
                "voice": "mysterious",
                "direction": "Hint at secrets, strategies, or exclusive knowledge",
                "sample_headline": "What successful traders know that you don't"
            }}
        ]
    }}
    </task>

    <important_notes>
    - All headlines must be recognizable as trading/financial product advertising
    - No promises of profit or guaranteed returns
    - Focus on education, tools, and informed decision-making
    - Maintain professional, responsible tone throughout
    - If mentioning any benefits, ensure risks are equally prominent in the overall ad
    </important_notes>
    """
    return prompt