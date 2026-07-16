"""
Tool: edit_interaction

Takes an existing interaction ID plus a natural-language instruction
("change the sentiment to positive", "add Dr. Sharma to the advisory
board follow-up") and uses the LLM to compute a field-level diff, then
applies it to the database row.

Also accepts an optional hcp_name, used purely to verify the instruction
actually refers to the interaction being targeted -- this prevents
silently editing the wrong record when the user names an HCP who isn't
part of the currently active interaction (e.g. no interaction has ever
been logged for them).
"""
from sqlalchemy.orm import Session

from app.llm_client import call_llm_json
from app.models.db_models import Interaction

EDIT_SYSTEM_PROMPT = """You are a data-editing assistant for a pharma CRM.
You will be given the CURRENT state of a logged HCP interaction (as JSON) and
an EDIT INSTRUCTION in natural language. Return ONLY a JSON object containing
just the fields that should change, using the same field names as the input.

Valid fields: interaction_type, topics_discussed, materials_shared,
samples_distributed, sentiment (must be exactly "Positive", "Neutral", or
"Negative"), outcomes, follow_up_actions.

Only include fields that the instruction actually asks to change. For list
fields (materials_shared, samples_distributed) return the FULL new list,
not just the delta. If the instruction mentions a sentiment word (positive,
neutral, negative, good, bad, etc.) anywhere, you MUST include the
"sentiment" field in your output, even if the instruction also mentions
other things like an HCP name.

Examples:
Instruction: "change the sentiment to positive for the meeting with Dr. Patel"
Output: {"sentiment": "Positive"}

Instruction: "mark it neutral and add a follow-up to send the brochure"
Output: {"sentiment": "Neutral", "follow_up_actions": "Send the brochure"}
"""


class HCPMismatchError(ValueError):
    """Raised when the instruction names an HCP that doesn't match the target interaction."""
    pass


def edit_interaction(
    db: Session, interaction_id: int, instruction: str, hcp_name: str = None
) -> Interaction:
    """
    Apply a natural-language edit instruction to an existing interaction.
    Returns the updated row.

    Raises ValueError if the interaction isn't found, or HCPMismatchError if
    hcp_name is provided and doesn't match the interaction's actual HCP --
    this stops the agent from silently editing the wrong record.
    """
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise ValueError(f"Interaction {interaction_id} not found")

    if hcp_name:
        actual_name = interaction.hcp.name if interaction.hcp else None
        if not actual_name or hcp_name.strip().lower() not in actual_name.lower():
            raise HCPMismatchError(
                f"The active interaction is with '{actual_name or 'an unspecified HCP'}', "
                f"not '{hcp_name}'. No logged interaction was found for '{hcp_name}' -- "
                "log one first, or clarify which interaction you mean."
            )

    current_state = {
        "interaction_type": interaction.interaction_type,
        "topics_discussed": interaction.topics_discussed,
        "materials_shared": interaction.materials_shared,
        "samples_distributed": interaction.samples_distributed,
        "sentiment": interaction.sentiment,
        "outcomes": interaction.outcomes,
        "follow_up_actions": interaction.follow_up_actions,
    }

    user_prompt = (
        f"CURRENT STATE:\n{current_state}\n\nEDIT INSTRUCTION:\n{instruction}"
    )
    diff = call_llm_json(EDIT_SYSTEM_PROMPT, user_prompt)

    for field, value in diff.items():
        if hasattr(interaction, field):
            setattr(interaction, field, value)

    db.commit()
    db.refresh(interaction)
    return interaction


TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "edit_interaction",
        "description": (
            "Modify an existing logged HCP interaction based on a natural-language "
            "instruction, e.g. 'mark the sentiment as positive' or 'add a follow-up "
            "to send the Phase III PDF'. Always pass hcp_name if the user's message "
            "names an HCP, so the system can verify it's editing the right record."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "interaction_id": {
                    "type": "integer",
                    "description": "ID of the interaction to edit, if known.",
                },
                "instruction": {
                    "type": "string",
                    "description": "Natural-language description of the desired change.",
                },
                "hcp_name": {
                    "type": "string",
                    "description": (
                        "Name of the HCP the user mentioned in their message, if any. "
                        "Used to verify the edit is being applied to the correct interaction."
                    ),
                },
            },
            "required": ["interaction_id", "instruction"],
        },
    },
}
