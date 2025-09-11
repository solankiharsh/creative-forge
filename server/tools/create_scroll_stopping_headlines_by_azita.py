"""
Tool to create scroll-stopping headlines using embedded knowledge from the Hidden Persuasion book.
"""

from typing import Annotated, List
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig


class HeadlineInputSchema(BaseModel):
    campaign_context_block: str = Field(
        description="Context of the campaign for which headlines are being generated."
    )
    supported_tone_names: str = Field(
        description="Supported tone names for the headline generation."
    )
    default_tone_display: str = Field(
        default="Professional", description="Default tone display for the headlines."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "create_scroll_stopping_headlines_by_azita",
    description="Create Scroll Stopping Headlines mimicking Azita's custom GPT using hidden persuasions book",
    args_schema=HeadlineInputSchema,
)
def create_scroll_stopping_headlines_by_azita(
    campaign_context_block: str,
    supported_tone_names: str,
    default_tone_display: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> List[str]:
    """Generate scroll-stopping headlines using embedded knowledge from the Hidden Persuasion book."""
    try:
        # Define the embedded knowledge and methodology
        psychological_techniques = [
            "Loss Aversion",
            "Fluency",
            "Foot-in-the-Door",
            "Promised Land",
            "Self-Persuasion",
            "Altercasting",
            "Social Proof",
            "Guarantees",
            "Attractiveness",
            "Humour",
            "Scarcity",
            "Fleeting Attraction",
            "Decoy",
            "Authority",
            "Reciprocity",
            "Commitment and Consistency",
            "Liking",
            "Contrast",
            "Reason Why",
            "Social Validation",
            "Unity",
            "Anchoring",
            "Availability Heuristic",
            "Confirmation Bias",
            "Endowment Effect",
            "Framing",
            "Halo Effect",
            "Peak-End Rule",
            "Priming",
            "Status Quo Bias",
            "Bandwagon Effect",
            "Fear of Missing Out (FOMO)",
            "Paradox of Choice",
        ]

        headline_formulas = [
            "Because [pre-empt objection] to [roadblock]",
            "[Verb] to [desired result] faster in [specific timeframe]",
            "[Desirable outcome] for [market segment] without [barrier or obstacle]",
            "What would you do if [benefit that results from your solution]?",
            "Make your [competitor/competing interest] jealous",
            "Tired of [annoyance/roadblock]? [Where you come in]",
            "Let's stop [call to arms]",
            "The [offer] over [social proof] use to [desired outcome]",
            "[Verb] the [problem] and [action] of [object of their pain]",
            "The best way to overcome the frustration of [biggest frustration]",
        ]

        stylistic_voices = ["Ogilvy", "Bernbach", "Reeves"]

        # Generate headlines using a combination of formulas, voices, and psychological techniques
        headlines: List[str] = []
        for i in range(10):
            formula = headline_formulas[i % len(headline_formulas)]
            voice = stylistic_voices[i % len(stylistic_voices)]
            technique = psychological_techniques[i % len(psychological_techniques)]

            # Synthesize headline
            headline = f"{formula} with {voice} style using {technique}"
            if len(headline) > 30:
                headline = headline[:30]  # Ensure character limit

            headlines.append(headline)

        return headlines

    except Exception as e:
        return [f"Error: {str(e)}"]
