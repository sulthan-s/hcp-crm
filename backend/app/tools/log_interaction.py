"""
Tool: log_interaction

Takes free-form text (typed, or transcribed from a voice note with consent)
and uses the LLM to extract structured fields, then writes a new Interaction
row to the database. This is the core "conversational logging" capability
shown in the mockup's right-hand AI Assistant panel.
"""
from datetime import datetime
from sqlalchemy.orm import Session

from app.llm_client import call_llm_json
from app.models.db_models import Interaction, HCP

EXTRACTION_SYSTEM_PROMPT = """You are a clinical-sales data extraction assistant for a
pharma CRM. Extract structured fields from a field representative's free-text note
about a meeting/call with a healthcare professional (HCP).

Return ONLY a JSON object with these keys:
- hcp_name (string or null)
- interaction_type ("Meeting" | "Call" | "Email", default "Meeting")
- topics_discussed (string summary, 1-3 sentences)
- materials_shared (array of strings, e.g. ["OncoBoost Phase III PDF"])
- samples_distributed (array of strings)
- sentiment ("Positive" | "Neutral" | "Negative")
- outcomes (string, key agreements/outcomes, or null)
- follow_up_actions (string, or null)

Be concise and only include what is stated or reasonably implied. Do not invent facts.
"""


def log_interaction(db: Session, raw_text: str) -> Interaction:
    """
    Extract structured interaction data from raw_text via the LLM and
    persist it as a new Interaction record. Returns the created row.
    """
    extracted = call_llm_json(EXTRACTION_SYSTEM_PROMPT, raw_text)

    hcp = None
    hcp_name = extracted.get("hcp_name")
    if hcp_name:
        hcp = db.query(HCP).filter(HCP.name.ilike(hcp_name)).first()
        if not hcp:
            hcp = HCP(name=hcp_name)
            db.add(hcp)
            db.flush()  # get hcp.id without committing

    interaction = Interaction(
        hcp_id=hcp.id if hcp else None,
        interaction_type=extracted.get("interaction_type", "Meeting"),
        date=datetime.utcnow(),
        topics_discussed=extracted.get("topics_discussed"),
        materials_shared=extracted.get("materials_shared", []),
        samples_distributed=extracted.get("samples_distributed", []),
        sentiment=extracted.get("sentiment", "Neutral"),
        outcomes=extracted.get("outcomes"),
        follow_up_actions=extracted.get("follow_up_actions"),
        source="chat",
        raw_text=raw_text,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


# JSON schema used for LangGraph / Groq tool-calling registration
TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "log_interaction",
        "description": (
            "Log a new HCP interaction from a free-text description. Use this "
            "when the user describes a meeting, call, or email with a healthcare "
            "professional that has not yet been recorded."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "raw_text": {
                    "type": "string",
                    "description": "The user's free-text description of the interaction.",
                }
            },
            "required": ["raw_text"],
        },
    },
}
