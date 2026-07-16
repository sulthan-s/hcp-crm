"""Run with: python -m app.seed"""
from app.database import SessionLocal, engine
from app.models.db_models import Base, HCP, Material

Base.metadata.create_all(bind=engine)
db = SessionLocal()

if db.query(HCP).count() == 0:
    db.add_all([
        HCP(name="Dr. Smith", specialty="Oncology", hospital="City General"),
        HCP(name="Dr. Sharma", specialty="Cardiology", hospital="Metro Health"),
        HCP(name="Dr. Patel", specialty="Endocrinology", hospital="Lakeside Clinic"),
    ])

if db.query(Material).count() == 0:
    db.add_all([
        Material(name="OncoBoost Phase III PDF", type="material", description="Phase III trial results deck"),
        Material(name="Product X Efficacy Brochure", type="material", description="Efficacy summary brochure"),
        Material(name="OncoBoost 50mg Sample", type="sample", description="Sample pack, 10 units"),
    ])

db.commit()
db.close()
print("Seed complete.")
