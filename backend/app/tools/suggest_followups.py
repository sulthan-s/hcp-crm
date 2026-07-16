"""
Tool: suggest_followups

Given a logged interaction, asks the LLM to propose 2-4 concrete next
actions for the rep (e.g. "Schedule follow-up meeting in 2 weeks",
"Send OncoBoost Phase III PDF"). Mirrors the "AI Suggested Follow-ups"
box in the mockup.
"""
from sqlalchemy.orm import Session

from app.llm_client import call_llm_json
from app.models.db_models import Interaction

SUGGEST_SYSTEM_PROMPT = """You are a pharma sales-enablement assistant.
Given a logged HCP interaction, suggest 2-4 concrete, actionable next steps
for the field representative. Consider sentiment, topics discussed, and
outcomes. Return ONLY a JSON object: {"suggestions": ["...", "..."]}.
Keep each suggestion under 12 words and immediately actionable.
"""


def suggest_followups(db: Session, interaction_id: int) -> list[str]:
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise ValueError(f"Interaction {interaction_id} not found")

    context = {
        "topics_discussed": interaction.topics_discussed,
        "sentiment": interaction.sentiment,
        "outcomes": interaction.outcomes,
        "materials_shared": interaction.materials_shared,
    }
    result = call_llm_json(SUGGEST_SYSTEM_PROMPT, str(context))
    return result.get("suggestions", [])


TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "suggest_followups",
        "description": (
            "Generate suggested follow-up actions for a logged HCP interaction, "
            "e.g. scheduling a next meeting or sending materials."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "interaction_id": {
                    "type": "integer",
                    "description": "ID of the interaction to generate suggestions for.",
                }
            },
            "required": ["interaction_id"],
        },
    },
}
