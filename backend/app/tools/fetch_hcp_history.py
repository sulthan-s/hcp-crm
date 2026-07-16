"""
Tool: fetch_hcp_history

Retrieves past logged interactions for a given HCP (by name or ID) so the
agent has context before logging or editing a new one, e.g. to avoid
duplicate follow-ups or to reference prior sentiment/topics.
"""
from sqlalchemy.orm import Session

from app.models.db_models import HCP, Interaction


def fetch_hcp_history(db: Session, hcp_name: str = None, hcp_id: int = None, limit: int = 5) -> list[dict]:
    hcp = None
    if hcp_id:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    elif hcp_name:
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()

    if not hcp:
        return []

    interactions = (
        db.query(Interaction)
        .filter(Interaction.hcp_id == hcp.id)
        .order_by(Interaction.date.desc())
        .limit(limit)
        .all()
    )

    return [
        {
            "id": i.id,
            "date": i.date.isoformat() if i.date else None,
            "topics_discussed": i.topics_discussed,
            "sentiment": i.sentiment,
            "outcomes": i.outcomes,
        }
        for i in interactions
    ]


TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "fetch_hcp_history",
        "description": (
            "Retrieve recent past interactions logged for a given HCP, to give "
            "context before logging or editing a new interaction."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "hcp_name": {
                    "type": "string",
                    "description": "Name (or partial name) of the HCP to look up.",
                }
            },
            "required": ["hcp_name"],
        },
    },
}
