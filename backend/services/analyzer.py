import json
from groq import Groq
from backend.config import GROQ_API_KEY, GROQ_MODEL
from backend.schemas import FitmentAnalysis, MergedProfile

from typing import Optional

def force_string(val) -> str:
    """
    Ensures that value is parsed into a clean flat string.
    Converts dictionaries and lists to a clean readable format.
    """
    if val is None:
        return ""
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, dict):
        # Format keys nicely and join them
        return " | ".join(f"{k.replace('_', ' ').title()}: {v}" for k, v in val.items())
    if isinstance(val, list):
        return ", ".join(str(item) for item in val)
    return str(val)

def force_list_of_strings(val) -> list:
    """
    Ensures that value is forced into a list of clean strings.
    """
    if val is None:
        return []
    if isinstance(val, list):
        return [force_string(item) for item in val if item is not None]
    if isinstance(val, str):
        # Split by newlines or commas
        if "\n" in val:
            return [item.strip() for item in val.split("\n") if item.strip()]
        return [item.strip() for item in val.split(",") if item.strip()]
    return [force_string(val)]

def generate_fitment_report(
    merged_profile: MergedProfile, 
    jd_text: str, 
    final_score: float,
    nlp_score: float,
    slm_score: float,
    api_key: Optional[str] = None
) -> FitmentAnalysis:
    """
    Sends the merged candidate profile, job description text, and scores to the SLM via Groq,
    producing a comprehensive fitment report structured as JSON.
    """
    active_key = api_key or GROQ_API_KEY
    if not active_key:
        print("Warning: Groq API Key is not set. Returning a placeholder Fitment Report.")
        return FitmentAnalysis(
            candidate_summary="API Key not configured. Please supply a GROQ_API_KEY to generate standard qualitative summaries.",
            strengths=["Key strengths cannot be evaluated without Groq API"],
            missing_skills=["Missing skills cannot be evaluated without Groq API"],
            fitment_explanation=f"Matches on basic keyword matching and embedding similarity with NLP: {nlp_score} and SLM: {slm_score}.",
            hiring_recommendation="Hold",
            required_qualifications=[],
            matching_qualifications=[],
            behavioral_analysis={}
        )
        
    client = Groq(api_key=active_key)
    
    # Customise the payload for token size safety
    candidate_profile_dict = merged_profile.dict()
    
    prompt = f"""
You are an expert HR recruitment specialist and talent analyzer.
Evaluate the candidate's eligibility for the job based on the merged parsed resume profile and scores.

Job Description (Requirements):
---
{jd_text}
---

Candidate Merged Profile (Resume Data):
---
{json.dumps(candidate_profile_dict, indent=2)}
---

Computed Match Scores:
- NLP Keyword Score: {nlp_score}/100
- SLM Semantic Score: {slm_score}/100
- Combined Final Score: {final_score}/100

Your task is to generate a comprehensive fitment report.
You must output a single valid JSON object containing exactly these fields:
1. "candidate_summary": A highly personalized executive summary of the candidate's background and suitability for this specific job description. Mention their name, their core areas of expertise, overall years of experience, and a direct analysis of how well their profile matches the job requirements. Value MUST be a simple flat string (DO NOT return a nested JSON object or dictionary).
2. "strengths": A list of the candidate's key strengths (technical or professional) that align directly with the job description. Value MUST be a list of strings.
3. "missing_skills": A list of critical skills or technologies mentioned in the Job Description that the candidate does not have or did not demonstrate in their resume. Value MUST be a list of strings.
4. "fitment_explanation": A thorough, qualitative explanation of the match. Do NOT repeat or restate the raw scores or numbers (like NLP Score, SLM Score, or Final Score) in this text since the recruiter can already see them on the dashboard gauges. Instead, focus entirely on the qualitative reasons: explain why they match or fall short of the role, highlighting the conceptual alignment of their past responsibilities, technologies, and project domains vs the JD. Specifically cite matching or contrasting elements (e.g. strong backend depth but lacks frontend React, or junior level vs required leadership). Value MUST be a simple flat string (DO NOT return a nested JSON object or dictionary).
5. "hiring_recommendation": Choose exactly one of these labels: "Interview", "Hold", "Reject" based on the fitment analysis. Value MUST be a simple flat string.
6. "required_qualifications": A list of credentials, degrees, certifications, or minimum years of experience explicitly requested in the Job Description (e.g., "B.S. in Computer Science", "AWS Certified Solutions Architect", "5+ years of full-stack experience"). Value MUST be a list of strings.
7. "matching_qualifications": A list of the EXACT strings from the "required_qualifications" list above that the candidate actually meets or possesses, based on their resume. Do not rephrase or alter these strings; they must match the strings in "required_qualifications" verbatim. Value MUST be a list of strings.
8. "behavioral_analysis": A JSON object containing exactly these keys:
   - "soft_skills_alignment": A short analysis of how the candidate's soft skills align with the expectations in the Job Description.
   - "culture_fit_rating": Exactly one of these values: "Strong Fit", "Moderate Fit", "Development Needed".
   - "work_style_insights": Description of how their preferred work environment and work style match the job setting.
   - "leadership_potential": Evaluation of their leadership, mentoring, or tech-ownership qualities.

CRITICAL: Return ONLY valid JSON. Ensure that "candidate_summary" and "fitment_explanation" are flat strings and NOT dictionaries. Do not include markdown code block syntax (like ```json), introduction, or follow-up chat.
"""

    try:
        completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": "You are a professional HR assessment model. You output nothing but pure JSON. Under no circumstances should you return nested objects inside string fields like candidate_summary or fitment_explanation."},
                {"role": "user", "content": prompt}
            ],
            model=GROQ_MODEL,
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        response_text = completion.choices[0].message.content.strip()
        data = json.loads(response_text)
        
        behavioral_data = data.get("behavioral_analysis", {})
        if not isinstance(behavioral_data, dict):
            behavioral_data = {}
            
        behavioral_analysis = {
            "soft_skills_alignment": force_string(behavioral_data.get("soft_skills_alignment", "No soft skills analysis provided.")),
            "culture_fit_rating": force_string(behavioral_data.get("culture_fit_rating", "Moderate Fit")),
            "work_style_insights": force_string(behavioral_data.get("work_style_insights", "No work style insights provided.")),
            "leadership_potential": force_string(behavioral_data.get("leadership_potential", "No leadership analysis provided."))
        }
        
        return FitmentAnalysis(
            candidate_summary=force_string(data.get("candidate_summary", "No summary provided.")),
            strengths=force_list_of_strings(data.get("strengths", [])),
            missing_skills=force_list_of_strings(data.get("missing_skills", [])),
            fitment_explanation=force_string(data.get("fitment_explanation", "No explanation provided.")),
            hiring_recommendation=force_string(data.get("hiring_recommendation", "Hold")),
            required_qualifications=force_list_of_strings(data.get("required_qualifications", [])),
            matching_qualifications=force_list_of_strings(data.get("matching_qualifications", [])),
            behavioral_analysis=behavioral_analysis
        )
    except Exception as e:
        print(f"Error during final fitment report generation: {str(e)}")
        # Provide a safe fallback if parser errors out
        return FitmentAnalysis(
            candidate_summary="An error occurred while compiling the LLM report. Please try again.",
            strengths=["Review candidate's skill list in the Profile tab"],
            missing_skills=["Compare skills lists manually"],
            fitment_explanation=f"Error details: {str(e)}",
            hiring_recommendation="Hold",
            required_qualifications=[],
            matching_qualifications=[],
            behavioral_analysis={}
        )
