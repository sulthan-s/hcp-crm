"""
Tool: search_materials

Searches the materials/samples catalog so the agent (or the "Materials
Shared / Samples Distributed" section of the form) can attach valid,
known items to an interaction rather than free-typed strings.
"""
from sqlalchemy.orm import Session

from app.models.db_models import Material


def search_materials(db: Session, query: str, type_filter: str = None) -> list[dict]:
    q = db.query(Material).filter(Material.name.ilike(f"%{query}%"))
    if type_filter:
        q = q.filter(Material.type == type_filter)
    results = q.limit(10).all()
    return [
        {"id": m.id, "name": m.name, "type": m.type, "description": m.description}
        for m in results
    ]


TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "search_materials",
        "description": (
            "Search the catalog of marketing materials and samples by name, "
            "e.g. to find 'OncoBoost Phase III PDF' before attaching it to an interaction."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search text, e.g. a drug or material name.",
                },
                "type_filter": {
                    "type": "string",
                    "enum": ["material", "sample"],
                    "description": "Optional filter to restrict to materials or samples.",
                },
            },
            "required": ["query"],
        },
    },
}
