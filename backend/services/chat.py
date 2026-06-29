import json
from typing import List, Dict, Optional
from groq import Groq
from backend.config import GROQ_API_KEY, GROQ_MODEL
from backend.schemas import ChatMessage

def generate_candidate_chat_response(
    candidate_name: str,
    job_description: str,
    merged_profile: dict,
    fitment_analysis: dict,
    nlp_score: float,
    slm_score: float,
    final_score: float,
    new_message: str,
    history: List[ChatMessage],
    api_key: Optional[str] = None
) -> str:
    """
    Assembles a system prompt enclosing the job description, the candidate's profile,
    and match scores. Sends the message history to Groq SLM to generate a recruiter-oriented reply.
    """
    active_key = api_key or GROQ_API_KEY
    if not active_key:
        return "System configuration error: Groq API Key is not set. Cannot run chat assistant."

    client = Groq(api_key=active_key)

    # Format the candidate's context data
    candidate_summary = fitment_analysis.get("candidate_summary", "No summary available.")
    strengths = fitment_analysis.get("strengths", [])
    gaps = fitment_analysis.get("missing_skills", [])
    req_quals = fitment_analysis.get("required_qualifications", [])
    mat_quals = fitment_analysis.get("matching_qualifications", [])

    candidate_skills = merged_profile.get("all_skills", [])
    education = merged_profile.get("education", [])
    experience = merged_profile.get("experience", [])
    years_exp = merged_profile.get("years_of_experience", 0.0)

    # Build the system instruction context
    system_prompt = f"""You are FitmentAI's recruiter assistant. Your job is to answer questions about a candidate relative to a specific job description.

Job Description (Requirements):
---
{job_description}
---

Candidate Name: {candidate_name}
Final Compatibility Score: {final_score:.1f}/100
- NLP Keyword Score: {nlp_score:.1f}/100
- SLM Semantic Score: {slm_score:.1f}/100

Candidate Extracted Profile:
- Summary: {candidate_summary}
- Total Years of Experience: {years_exp} years
- Key Strengths: {', '.join(strengths) if strengths else 'None listed'}
- Critical Gaps (Missing Skills): {', '.join(gaps) if gaps else 'None detected'}
- Required Qualifications: {json.dumps(req_quals)}
- Candidate's Matching Qualifications: {json.dumps(mat_quals)}
- All Extracted Skills: {', '.join(candidate_skills)}

Detailed Work Experience:
{json.dumps(experience, indent=2)}

Detailed Education:
{json.dumps(education, indent=2)}

Guidelines:
1. Speak directly to the recruiter. Answer their questions accurately based ONLY on the candidate's profile.
2. If the candidate does not have a skill, degree, or experience requested, be honest and point out the gap. Do NOT make up or hallucinate any qualifications.
3. Be professional, concise, and helpful. You can generate email templates, draft interview questions, or explain match details when requested.
"""

    # Format history for Groq client messages list
    messages = [{"role": "system", "content": system_prompt}]
    for msg in history:
        messages.append({"role": msg.role, "content": msg.content})
    
    # Append the new user message
    messages.append({"role": "user", "content": new_message})

    try:
        completion = client.chat.completions.create(
            messages=messages,
            model=GROQ_MODEL,
            temperature=0.4,
        )
        return completion.choices[0].message.content.strip()
    except Exception as e:
        return f"Error communicating with AI assistant: {str(e)}"
