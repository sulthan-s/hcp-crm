"""
SQLAlchemy models for the HCP CRM.

Tables:
- hcps: healthcare professionals a rep interacts with
- interactions: logged interactions (form or chat-originated)
- materials: marketing materials / samples catalog
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, JSON, Enum
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class HCP(Base):
    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    specialty = Column(String(255), nullable=True)
    hospital = Column(String(255), nullable=True)

    interactions = relationship("Interaction", back_populates="hcp")


class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False, default="material")  # material | sample
    description = Column(Text, nullable=True)


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=True)
    interaction_type = Column(String(50), default="Meeting")  # Meeting/Call/Email
    date = Column(DateTime, default=datetime.utcnow)
    attendees = Column(String(500), nullable=True)
    topics_discussed = Column(Text, nullable=True)
    materials_shared = Column(JSON, default=list)   # list[str] of material ids/names
    samples_distributed = Column(JSON, default=list)  # list[str]
    sentiment = Column(String(20), default="Neutral")  # Positive/Neutral/Negative
    outcomes = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)
    source = Column(String(20), default="form")  # form | chat
    raw_text = Column(Text, nullable=True)  # original free text if chat-originated
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")
