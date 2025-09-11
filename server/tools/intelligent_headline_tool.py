from pydantic import BaseModel, Field
from typing import Optional, Annotated, List
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig


class IntelligentHeadlineInputSchema(BaseModel):
    objective: str = Field(description="The main objective or USP of the headline.")
    stylistic_voice: Optional[str] = Field(
        description="The stylistic voice to use: Ogilvy, Bernbach, or Reeves."
    )
    persuasive_trigger: Optional[str] = Field(
        description="The persuasive trigger to apply from the Hidden Persuasion techniques."
    )
    tool_call_id: Annotated[str, InjectedToolCallId]


@tool(
    "intelligent_headline_tool",
    description="An intelligent headline generation tool that uses the Hidden Persuasion document knowledge",
    args_schema=IntelligentHeadlineInputSchema,
)
def intelligent_headline_tool(
    objective: str,
    stylistic_voice: Optional[str],
    persuasive_trigger: Optional[str],
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> List[str]:
    """Generates headlines using psychological techniques from the Hidden Persuasion document."""
    try:
        # Define headline formulas
        headline_formulas = [
            "The secret to [desired outcome] is [feature/benefit].",
            "Why do you [aspirational reason] for [desired benefit]?",
            "[Action word] [desired result] in [specific timeframe].",
            "Start with [small action] to [larger benefit].",
            "The [offer] over [social proof] use to [desired outcome].",
            "How to [desired action].",
            "[Service/product], simplified.",
            "[What it is] for [who it's for].",
        ]

        # Define stylistic voices
        stylistic_voices = {
            "Ogilvy": "Authoritative, clear, and benefit-driven.",
            "Bernbach": "Clever, witty, and emotional.",
            "Reeves": "Direct and single-minded.",
        }

        # Define persuasive triggers
        persuasive_triggers = [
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
            "That's Not All",
            "Mere Exposure",
            "Anchoring",
            "Astroturfing",
            "Anthropomorphism",
            "Trustworthiness",
            "Disrupt & Reframe",
            "Acknowledging Resistance",
            "Metaphors",
            "Implementation Intentions",
            "Reciprocity",
            "God Terms",
            "Sex",
            "Authority",
            "Recency & Primacy",
            "Fear Appeals",
            "Doublespeak",
            "Projection",
            "Door-in-the-Face",
            "Subliminals",
            "Chunking",
        ]

        # Validate inputs
        if stylistic_voice and stylistic_voice not in stylistic_voices:
            raise ValueError(
                f"Invalid stylistic voice. Choose from: {list(stylistic_voices.keys())}"
            )

        if persuasive_trigger and persuasive_trigger not in persuasive_triggers:
            raise ValueError(
                f"Invalid persuasive trigger. Choose from: {persuasive_triggers}"
            )

        # Generate headlines
        headlines: list[str] = []
        for formula in headline_formulas:
            headline = formula.replace("[desired outcome]", objective)
            if stylistic_voice:
                headline += f" Style: {stylistic_voices[stylistic_voice]}"
            if persuasive_trigger:
                headline += f" Trigger: {persuasive_trigger}"
            headlines.append(headline)

        return headlines

    except Exception as e:
        return [f"Error: {str(e)}"]
