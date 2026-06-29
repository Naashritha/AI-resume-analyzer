from sqlalchemy import Column, Integer, String, Float, Text, DateTime, JSON
from datetime import datetime, timezone
from backend.database import Base

class FitmentAnalysisModel(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    job_title = Column(String, index=True, nullable=True)
    job_description = Column(Text, nullable=False)
    resume_filename = Column(String, nullable=False)
    candidate_name = Column(String, nullable=True)
    candidate_email = Column(String, nullable=True)
    candidate_phone = Column(String, nullable=True)
    
    nlp_score = Column(Float, nullable=False)
    slm_score = Column(Float, nullable=False)
    final_score = Column(Float, nullable=False)
    
    # Store JSON data directly
    merged_profile = Column(JSON, nullable=False)  # Merged NLP + SLM JSON
    fitment_analysis = Column(JSON, nullable=False)  # SLM evaluation JSON (summary, strengths, suggestions, etc.)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class JDPresetModel(Base):
    __tablename__ = "jd_presets"

    id = Column(Integer, primary_key=True, index=True)
    preset_name = Column(String, unique=True, index=True, nullable=False)
    job_description = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
