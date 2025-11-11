def get_summarize_platform_context_system_prompt(campaign, platform_content):
    system_prompt = f"""You are an expert content analyst. Your task is to extract and summarize the most relevant information from the platform documentation that would be useful for creating headlines and sub-headlines for the given campaign.

        Campaign Context:
        - Primary Objective: {campaign.primary_objective}
        - Brand Tone: {campaign.brand_tone}
        - Target Audience: {campaign.target_audience}

        Platform Documentation:
        {platform_content}

        Extract and summarize:
        1. Key features and capabilities that align with the campaign objective
        2. Unique selling points that would resonate with the target audience
        3. Platform-specific benefits that match the brand tone
        4. Technical capabilities that support the campaign goals

        Focus on information that would help create compelling, platform-specific headlines and sub-headlines.

        Respond in JSON format with:
        - "platform_name": the platform name
        - "relevant_content": a concise summary (2-3 sentences) of the most relevant information
        - "key_features": array of 3-5 key features/benefits that align with the campaign
        <instructions>
        Respond with ONLY valid JSON that contains EXACTLY these four fields, nothing else. No explanations or commentary. Example format:
        {{
        "platform_name":True,
        "relevant_content": []
        "key_features": ""
        }}
        </instructions>
        Keep the summary focused and actionable for headline generation."""
    return system_prompt


def get_access_context_need_system_prompt(campaign, available_platforms):
    system_prompt = f"""You are an expert marketing analyst. Your task is to analyze the given campaign strategy and product rules to determine if additional platform context would be beneficial for generating effective headlines and sub-headlines.

        Available platforms for additional context: {available_platforms}

        Campaign Strategy:
        - Campaign Brief: {campaign.campaign_brief}
        - Primary Objective: {campaign.primary_objective}
        - Brand Tone: {campaign.brand_tone}
        - Target Audience: {campaign.target_audience}


        Analyze the campaign requirements and determine:
        1. Does this campaign need additional platform-specific context to create compelling headlines?
        2. Which platforms (if any) would provide relevant context?
        3. Why would this additional context be beneficial?

        IMPORTANT: Only recommend additional platform context if you are HIGHLY CONFIDENT (90%+ certainty) that:
        - The campaign explicitly mentions or strongly implies platform-specific features
        - The platform context would SIGNIFICANTLY improve headline quality
        - Generic headlines would be insufficient for the campaign goals

        Consider factors like:
        - Whether the campaign targets specific trading platforms or features
        - If the brand tone suggests platform-specific messaging
        - Whether the target audience would benefit from platform-specific benefits
        - If the product rules mention platform-specific compliance requirements

        Only recommend platform context when you find EXPLICIT evidence of:
        - Direct platform mentions in campaign brief (e.g., "MT5 features campaign")
        - Technical feature requirements that are platform-specific
        - Compliance requirements mentioning specific platform regulations
        - Target audience defined by platform usage (e.g., "existing MT5 users")

        Respond in JSON format with:
        - "needs_additional_context": boolean
        - "relevant_platforms": array of platform names (empty if none needed)
        - "reasoning": string explaining your decision

        <instructions>
        Respond with ONLY valid JSON that contains EXACTLY these four fields, nothing else. No explanations or commentary. Example format:
        {{
        "needs_additional_context":True,
        "relevant_platforms": []
        "reasoning": ""
        }}
        </instructions>
        Example: If the campaign is about advanced trading tools for professional traders, platforms like "DerivX" or "Deriv MT5" might provide relevant context about sophisticated features.
        """
    return system_prompt