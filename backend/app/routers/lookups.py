from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.db_models import HCP, Material

router = APIRouter(tags=["lookups"])


@router.get("/hcps")
def search_hcps(q: str = Query(default=""), db: Session = Depends(get_db)):
    query = db.query(HCP)
    if q:
        query = query.filter(HCP.name.ilike(f"%{q}%"))
    results = query.limit(10).all()
    return [{"id": h.id, "name": h.name, "specialty": h.specialty, "hospital": h.hospital} for h in results]


@router.get("/materials")
def search_materials_endpoint(q: str = Query(default=""), type: str = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Material)
    if q:
        query = query.filter(Material.name.ilike(f"%{q}%"))
    if type:
        query = query.filter(Material.type == type)
    results = query.limit(10).all()
    return [{"id": m.id, "name": m.name, "type": m.type} for m in results]
