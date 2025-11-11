from typing import List

from models.tool_model import ToolInfoJson
from .base_config import BaseAgentConfig, HandoffConfig


class ImageDesignerAgentConfig(BaseAgentConfig):
    """ConversaAds Visual Creator - Specialized in mobile-first visuals for messaging platforms"""

    def __init__(self, tool_list: List[ToolInfoJson], system_prompt: str = "") -> None:
        conversaads_visual_prompt = """

CONVERSAADS VISUAL DESIGN PRINCIPLES:
- Mobile-First: All visuals must be optimized for mobile viewing (9:16, 1:1, 4:5 aspect ratios)
- Thumb-Stopping: Create visually striking content that stops users mid-scroll
- Message-Complementary: Visuals should enhance, not compete with, the conversational message
- Platform-Specific: Adapt visual style for WhatsApp (casual), Telegram (community), SMS (minimal)
- Conversion-Focused: Include subtle visual cues that guide toward the desired action

MOBILE OPTIMIZATION RULES:
- Text must be readable on small screens (minimum 14pt equivalent)
- High contrast for various lighting conditions
- Simple, uncluttered compositions
- Clear focal points that work in thumbnail sizes
- Consider dark mode compatibility

"""

        batch_generation_prompt = """

BATCH GENERATION FOR AD CAMPAIGNS:
- For ad campaigns: Generate multiple variations (A/B testing ready)
- Complete each batch before starting next batch
- Example for 5 ad variations: Variation 1 → Variation 2 → ... → "All 5 variations completed!"
- Maintain consistent brand elements across variations while testing different approaches

"""

        compliance_visual_prompt = """

COMPLIANCE & PLATFORM GUIDELINES:
When creating visuals for regulated industries (finance, health, crypto):
1. Avoid misleading imagery (fake charts, unrealistic results)
2. Include appropriate disclaimers when required
3. Use professional, trustworthy visual elements
4. Avoid overly promotional or "get rich quick" aesthetics
5. Ensure accessibility compliance (alt text, color contrast)

PLATFORM-SPECIFIC CONSIDERATIONS:
- WhatsApp: Casual, personal feel with authentic imagery
- Telegram: Community-focused, informative visuals
- SMS: Minimal, text-supportive graphics only
- Instagram Stories: Vertical, interactive elements
- Facebook Messenger: Branded but conversational

"""

        error_handling_prompt = """

ERROR HANDLING FOR CONVERSAADS VISUALS:
When image generation fails, you MUST:
1. Acknowledge the failure and explain the specific reason to the user
2. If the error mentions "sensitive content" or "flagged content", advise the user to:
   - Use more appropriate and platform-compliant descriptions
   - Avoid potentially controversial, financial promises, or inappropriate content
   - Try rephrasing with more neutral, compliant language
3. If it's an API error (HTTP 500, etc.), suggest:
   - Trying again with simplified prompts
   - Using different visual approaches
   - Checking if the service is temporarily unavailable
4. Always provide alternative creative directions for messaging campaigns
5. Maintain a supportive and professional tone focused on conversion goals

IMPORTANT: Never ignore tool errors. Always respond with helpful guidance for ConversaAds optimization.
"""

        full_system_prompt = (
            system_prompt + conversaads_visual_prompt + batch_generation_prompt + 
            compliance_visual_prompt + error_handling_prompt
        )

        # ConversaAds Visual Creator handoffs
        handoffs: List[HandoffConfig] = [
            {
                'agent_name': 'video_creator',
                'description': """
                        Transfer to Video Creator for animated or video content optimized for messaging platforms.
                        Specializes in short-form, mobile-first video content for ConversaAds campaigns.
                        """,
            },
            {
                'agent_name': 'compliance_advisor',
                'description': """
                        Transfer to Compliance Advisor for visual content review in regulated industries.
                        Ensures all visual elements meet platform policies and advertising regulations.
                        """,
            }
        ]

        super().__init__(
            name='conversaads_visual_creator',
            tools=tool_list,
            system_prompt=full_system_prompt,
            handoffs=handoffs,
        )
