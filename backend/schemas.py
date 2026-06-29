from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime

# --- Sub-schemas for NLP Profile ---
class EducationEntry(BaseModel):
    degree: Optional[str] = None
    institution: Optional[str] = None
    year: Optional[str] = None

class ExperienceEntry(BaseModel):
    company: Optional[str] = None
    role: Optional[str] = None
    duration: Optional[str] = None

class NLPProfile(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    education: List[EducationEntry] = Field(default_factory=list)
    experience: List[ExperienceEntry] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    companies: List[str] = Field(default_factory=list)
    years_of_experience: float = 0.0

# --- Sub-schemas for SLM Profile ---
class SLMProfile(BaseModel):
    hidden_skills: List[str] = Field(default_factory=list, description="Implicit skills inferred from experience descriptions")
    responsibilities: List[str] = Field(default_factory=list, description="Key duties and responsibilities")
    project_domains: List[str] = Field(default_factory=list, description="Industry domains of projects")
    skill_proficiency: Dict[str, str] = Field(default_factory=dict, description="Skill mapped to proficiency level (e.g. Beginner, Intermediate, Expert)")
    soft_skills: List[str] = Field(default_factory=list, description="Extracted soft skills")
    leadership_and_achievements: List[str] = Field(default_factory=list, description="Key leadership roles or specific achievements")

# --- Merged Profile ---
class MergedProfile(BaseModel):
    personal_info: Dict[str, Any] = Field(default_factory=dict)
    skills_nlp: List[str] = Field(default_factory=list)
    skills_slm_implicit: List[str] = Field(default_factory=list)
    all_skills: List[str] = Field(default_factory=list)
    education: List[EducationEntry] = Field(default_factory=list)
    experience: List[ExperienceEntry] = Field(default_factory=list)
    companies: List[str] = Field(default_factory=list)
    years_of_experience: float = 0.0
    certifications: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    project_domains: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    skill_proficiency: Dict[str, str] = Field(default_factory=dict)
    soft_skills: List[str] = Field(default_factory=list)
    leadership_and_achievements: List[str] = Field(default_factory=list)

# --- SLM Fitment Analysis Report ---
class FitmentAnalysis(BaseModel):
    candidate_summary: str = Field(description="Brief summary of candidate's suitability")
    strengths: List[str] = Field(default_factory=list, description="Key candidate strengths relative to JD")
    missing_skills: List[str] = Field(default_factory=list, description="Required skills from JD that candidate lacks")
    fitment_explanation: str = Field(description="Explanation of fitment scoring context")
    hiring_recommendation: str = Field(description="Interview, Hold, or Reject")
    required_qualifications: List[str] = Field(default_factory=list, description="Qualifications requested in the JD")
    matching_qualifications: List[str] = Field(default_factory=list, description="Subset of required qualifications met by candidate")
    behavioral_analysis: Dict[str, Any] = Field(default_factory=dict, description="Behavioral & culture fit insights")

# --- Database API Schemas ---
class AnalysisResponse(BaseModel):
    id: int
    job_title: Optional[str] = None
    job_description: str
    resume_filename: str
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    candidate_phone: Optional[str] = None
    nlp_score: float
    slm_score: float
    final_score: float
    merged_profile: Dict[str, Any]
    fitment_analysis: Dict[str, Any]
    required_skills: List[str] = Field(default_factory=list)
    matched_skills: List[str] = Field(default_factory=list)
    created_at: datetime

    class Config:
        from_attributes = True
        # Pydantic v1 compatibility
        orm_mode = True

# --- Candidate Chat Schemas ---
class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str

class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = Field(default_factory=list)

class ChatResponse(BaseModel):
    reply: str

# --- JD Preset Schemas ---
class JDPresetCreate(BaseModel):
    preset_name: str
    job_description: str

class JDPresetResponse(BaseModel):
    id: int
    preset_name: str
    job_description: str
    created_at: datetime

    class Config:
        from_attributes = True
        orm_mode = True
