import os
from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, status, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
import json

from backend.database import engine, get_db, Base
from backend.models import FitmentAnalysisModel, JDPresetModel
from backend.schemas import AnalysisResponse, ChatRequest, ChatResponse, JDPresetCreate, JDPresetResponse
from backend.services.parser import parse_pdf
from backend.services.nlp_extractor import extract_nlp_profile
from backend.services.slm_extractor import extract_slm_profile
from backend.services.merger import merge_profiles
from backend.services.scoring import compute_scores
from backend.services.analyzer import generate_fitment_report
from backend.services.chat import generate_candidate_chat_response

def add_dynamic_skills(analysis):
    from backend.services.scoring import extract_skills_from_text
    jd_skills = extract_skills_from_text(analysis.job_description)
    candidate_skills = analysis.merged_profile.get("all_skills", [])
    candidate_skills_lower = {s.lower() for s in candidate_skills}
    
    formatted_required = []
    formatted_matched = []
    
    for skill in jd_skills:
        display_skill = skill.upper() if len(skill) <= 3 else skill.title()
        if skill.lower() == "nodejs": display_skill = "Node.js"
        elif skill.lower() == "nextjs": display_skill = "Next.js"
        elif skill.lower() == "cicd": display_skill = "CI/CD"
        
        formatted_required.append(display_skill)
        if skill.lower() in candidate_skills_lower:
            formatted_matched.append(display_skill)
            
    # Ensure qualifications exist in fitment_analysis for database/response safety
    if analysis.fitment_analysis is None:
        analysis.fitment_analysis = {}
    elif not isinstance(analysis.fitment_analysis, dict):
        try:
            analysis.fitment_analysis = json.loads(analysis.fitment_analysis)
        except:
            analysis.fitment_analysis = {}
            
    if "required_qualifications" not in analysis.fitment_analysis or not isinstance(analysis.fitment_analysis["required_qualifications"], list):
        analysis.fitment_analysis["required_qualifications"] = []
    if "matching_qualifications" not in analysis.fitment_analysis or not isinstance(analysis.fitment_analysis["matching_qualifications"], list):
        analysis.fitment_analysis["matching_qualifications"] = []
    if "behavioral_analysis" not in analysis.fitment_analysis or not isinstance(analysis.fitment_analysis["behavioral_analysis"], dict):
        analysis.fitment_analysis["behavioral_analysis"] = {}
        
    behav = analysis.fitment_analysis["behavioral_analysis"]
    if "soft_skills_alignment" not in behav: behav["soft_skills_alignment"] = "Not evaluated"
    if "culture_fit_rating" not in behav: behav["culture_fit_rating"] = "Moderate Fit"
    if "work_style_insights" not in behav: behav["work_style_insights"] = "Not evaluated"
    if "leadership_potential" not in behav: behav["leadership_potential"] = "Not evaluated"

    analysis.required_skills = sorted(list(set(formatted_required)))
    analysis.matched_skills = sorted(list(set(formatted_matched)))
    return analysis

# Initialize database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Resume Fitment Analyzer API")

# Allow CORS for React Frontend (typically running on port 5173 or 3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins for local ease-of-use
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "running", "message": "AI Resume Fitment Analyzer Backend is ready."}

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_resume(
    resume: UploadFile = File(...),
    jd_text: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None),
    x_groq_api_key: Optional[str] = Header(None),
    nlp_weight: Optional[float] = Form(0.4),
    slm_weight: Optional[float] = Form(0.6),
    db: Session = Depends(get_db)
):
    """
    Analyzes an uploaded resume against a job description.
    Job description can be passed as plain text or an uploaded PDF.
    """
    # 1. Validate inputs
    if not resume.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume must be a PDF file."
        )

    # 2. Extract texts
    try:
        resume_bytes = await resume.read()
        resume_text = parse_pdf(resume_bytes, resume.filename)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to parse resume PDF: {str(e)}"
        )

    # Get Job Description text
    final_jd_text = ""
    if jd_file and jd_file.filename:
        if not jd_file.filename.endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Job description file must be a PDF."
            )
        try:
            jd_bytes = await jd_file.read()
            final_jd_text = parse_pdf(jd_bytes, jd_file.filename)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Failed to parse Job Description PDF: {str(e)}"
            )
    elif jd_text:
        final_jd_text = jd_text.strip()
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either job description text or upload a job description PDF."
        )

    if not final_jd_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job description text is empty."
        )

    try:
        # 3. NLP Extraction (Clean, tokenize, regex, keyword matching)
        nlp_profile = extract_nlp_profile(resume_text)

        # 4. SLM Extraction (Contextual, implicit skills, achievements via Groq)
        slm_profile = extract_slm_profile(resume_text, api_key=x_groq_api_key)

        # 5. Merge Outputs
        merged_profile = merge_profiles(nlp_profile, slm_profile)

        # 6. Scoring Calculations (NLP keyword overlap + SLM nomic-embed cosine similarity)
        nlp_score, slm_score, final_score = compute_scores(
            resume_text=resume_text,
            jd_text=final_jd_text,
            candidate_skills=merged_profile.all_skills,
            nlp_weight=nlp_weight,
            slm_weight=slm_weight
        )

        # 7. Generate Fitment Report (Summary, gaps, tips, recommendation)
        fitment_report = generate_fitment_report(
            merged_profile=merged_profile,
            jd_text=final_jd_text,
            final_score=final_score,
            nlp_score=nlp_score,
            slm_score=slm_score,
            api_key=x_groq_api_key
        )

        # Extract Job Title from JD or fallback to generic
        job_title = "Position Match"
        jd_lines = [line.strip() for line in final_jd_text.split('\n') if line.strip()]
        if jd_lines:
            # Simple heuristic: first line is often the job title
            job_title = jd_lines[0][:100]

        # 8. Store in Database
        db_analysis = FitmentAnalysisModel(
            job_title=job_title,
            job_description=final_jd_text,
            resume_filename=resume.filename,
            candidate_name=merged_profile.personal_info.get("name"),
            candidate_email=merged_profile.personal_info.get("email"),
            candidate_phone=merged_profile.personal_info.get("phone"),
            nlp_score=nlp_score,
            slm_score=slm_score,
            final_score=final_score,
            merged_profile=merged_profile.dict(),
            fitment_analysis=fitment_report.dict()
        )
        
        db.add(db_analysis)
        db.commit()
        db.refresh(db_analysis)
        
        return add_dynamic_skills(db_analysis)

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during analysis workflow execution: {str(e)}"
        )

@app.get("/history", response_model=List[AnalysisResponse])
def get_history(db: Session = Depends(get_db)):
    """
    Returns all previous fitment analyses sorted by creation date.
    """
    analyses = db.query(FitmentAnalysisModel).order_by(FitmentAnalysisModel.created_at.desc()).all()
    return [add_dynamic_skills(a) for a in analyses]

@app.get("/history/{analysis_id}", response_model=AnalysisResponse)
def get_analysis_by_id(analysis_id: int, db: Session = Depends(get_db)):
    """
    Retrieves a specific fitment analysis by ID.
    """
    analysis = db.query(FitmentAnalysisModel).filter(FitmentAnalysisModel.id == analysis_id).first()
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {analysis_id} not found."
        )
    return add_dynamic_skills(analysis)

@app.post("/history/{analysis_id}/chat", response_model=ChatResponse)
def chat_with_candidate(
    analysis_id: int,
    req: ChatRequest,
    x_groq_api_key: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Handles ongoing chat conversations with a candidate's profile context.
    """
    analysis = db.query(FitmentAnalysisModel).filter(FitmentAnalysisModel.id == analysis_id).first()
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {analysis_id} not found."
        )
    
    # Ensure qualifications / keys are normalized
    analysis = add_dynamic_skills(analysis)
    
    reply = generate_candidate_chat_response(
        candidate_name=analysis.candidate_name or "Unknown Candidate",
        job_description=analysis.job_description,
        merged_profile=analysis.merged_profile,
        fitment_analysis=analysis.fitment_analysis,
        nlp_score=analysis.nlp_score,
        slm_score=analysis.slm_score,
        final_score=analysis.final_score,
        new_message=req.message,
        history=req.history,
        api_key=x_groq_api_key
    )
    
    return ChatResponse(reply=reply)

@app.delete("/history/{analysis_id}")
def delete_analysis_by_id(analysis_id: int, db: Session = Depends(get_db)):
    """
    Deletes a specific analysis record from database.
    """
    analysis = db.query(FitmentAnalysisModel).filter(FitmentAnalysisModel.id == analysis_id).first()
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {analysis_id} not found."
        )
    db.delete(analysis)
    db.commit()
    return {"message": f"Successfully deleted analysis record {analysis_id}"}

@app.post("/analyze-batch", response_model=List[AnalysisResponse])
async def analyze_batch(
    resumes: List[UploadFile] = File(...),
    jd_text: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    """
    Analyzes multiple resumes against a single job description.
    Returns the list of saved analyses sorted by final_score descending.
    """
    # 1. Extract Job Description text (once for the whole batch)
    final_jd_text = ""
    if jd_file and jd_file.filename:
        if not jd_file.filename.endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Job description file must be a PDF."
            )
        try:
            jd_bytes = await jd_file.read()
            final_jd_text = parse_pdf(jd_bytes, jd_file.filename)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Failed to parse Job Description PDF: {str(e)}"
            )
    elif jd_text:
        final_jd_text = jd_text.strip()
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either job description text or upload a job description PDF."
        )

    if not final_jd_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job description text is empty."
        )

    # 2. Extract job title
    job_title = "Position Match"
    jd_lines = [line.strip() for line in final_jd_text.split('\n') if line.strip()]
    if jd_lines:
        job_title = jd_lines[0][:100]

    results = []
    
    # 3. Iterate and parse each resume
    for resume in resumes:
        if not resume.filename.endswith(".pdf"):
            print(f"Skipping non-PDF file: {resume.filename}")
            continue
            
        try:
            # We must seek to 0 in case the file pointer is at the end
            await resume.seek(0)
            resume_bytes = await resume.read()
            resume_text = parse_pdf(resume_bytes, resume.filename)
            
            # NLP extraction
            nlp_profile = extract_nlp_profile(resume_text)
            
            # SLM extraction
            slm_profile = extract_slm_profile(resume_text)
            
            # Merge
            merged_profile = merge_profiles(nlp_profile, slm_profile)
            
            # Scoring
            nlp_score, slm_score, final_score = compute_scores(
                resume_text=resume_text,
                jd_text=final_jd_text,
                candidate_skills=merged_profile.all_skills
            )
            
            # Fitment report
            fitment_report = generate_fitment_report(
                merged_profile=merged_profile,
                jd_text=final_jd_text,
                final_score=final_score,
                nlp_score=nlp_score,
                slm_score=slm_score
            )
            
            # Create database model
            db_analysis = FitmentAnalysisModel(
                job_title=job_title,
                job_description=final_jd_text,
                resume_filename=resume.filename,
                candidate_name=merged_profile.personal_info.get("name"),
                candidate_email=merged_profile.personal_info.get("email"),
                candidate_phone=merged_profile.personal_info.get("phone"),
                nlp_score=nlp_score,
                slm_score=slm_score,
                final_score=final_score,
                merged_profile=merged_profile.dict(),
                fitment_analysis=fitment_report.dict()
            )
            
            db.add(db_analysis)
            db.commit()
            db.refresh(db_analysis)
            results.append(db_analysis)
            
        except Exception as e:
            db.rollback()
            print(f"Error processing resume {resume.filename} in batch screening: {str(e)}")
            continue

    if not results:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No valid resumes were successfully analyzed in the batch."
        )

    results.sort(key=lambda x: x.final_score, reverse=True)
    return [add_dynamic_skills(r) for r in results]

# --- JD Preset Endpoints ---
@app.post("/jd-presets", response_model=JDPresetResponse)
def create_jd_preset(preset: JDPresetCreate, db: Session = Depends(get_db)):
    db_preset = JDPresetModel(
        preset_name=preset.preset_name,
        job_description=preset.job_description
    )
    try:
        db.add(db_preset)
        db.commit()
        db.refresh(db_preset)
        return db_preset
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Preset with this name might already exist.")

@app.get("/jd-presets", response_model=List[JDPresetResponse])
def get_jd_presets(db: Session = Depends(get_db)):
    return db.query(JDPresetModel).order_by(JDPresetModel.created_at.desc()).all()

@app.delete("/jd-presets/{preset_id}")
def delete_jd_preset(preset_id: int, db: Session = Depends(get_db)):
    preset = db.query(JDPresetModel).filter(JDPresetModel.id == preset_id).first()
    if not preset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Preset not found")
    db.delete(preset)
    db.commit()
    return {"message": "Preset deleted successfully"}
