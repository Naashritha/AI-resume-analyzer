import json
import re
from groq import Groq
from backend.config import GROQ_API_KEY, GROQ_MODEL
from backend.schemas import SLMProfile

from typing import Optional

def extract_slm_profile(text: str, api_key: Optional[str] = None) -> SLMProfile:
    """
    Sends the raw resume text to the SLM via Groq API to extract contextual and implicit insights,
    parsing the output into an SLMProfile schema.
    """
    active_key = api_key or GROQ_API_KEY
    if not active_key:
        # Return empty profile if API key is missing to avoid crashes,
        # but log a warning.
        print("Warning: Groq API Key is not set. Returning empty SLM Profile.")
        return SLMProfile()

    client = Groq(api_key=active_key)
    
    prompt = f"""
You are an expert recruitment system and small language model (SLM) parsing assistant.
Analyze the following candidate resume text and extract high-level contextual information.

Candidate Resume Text:
---
{text}
---

Your response MUST be a single, valid JSON object with the following fields:
1. "hidden_skills": A list of implicit/hidden technical skills that are clearly demonstrated in their experience descriptions but might not be explicitly listed in their "skills" section (e.g., "REST API", "Database Tuning", "Agile Testing", etc.).
2. "responsibilities": A list of key duties, ownerships, or responsibilities they held in their jobs (e.g., "Led team of 4 engineers", "Architected cloud migration").
3. "project_domains": A list of industry domains their projects belong to (e.g., "Fintech", "E-commerce", "Healthtech", "DevOps", "AI/ML").
4. "skill_proficiency": A dictionary mapping key technical skills from the resume to their proficiency level. Only use these values for levels: "Beginner", "Intermediate", or "Expert" based on years of usage or achievements.
5. "soft_skills": A list of soft/interpersonal skills demonstrated (e.g., "Collaboration", "Public Speaking", "Problem Solving", "Conflict Resolution").
6. "leadership_and_achievements": A list of leadership indicators or notable achievements (e.g., "Reduced server latency by 40%", "Organized local Python meetup", "Promoted to Senior Lead").

Return ONLY valid JSON. Do not include markdown code block syntax (like ```json), introduction, or follow-up chat.
"""

    try:
        completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": "You are a professional JSON data extraction model. You output nothing but pure JSON."},
                {"role": "user", "content": prompt}
            ],
            model=GROQ_MODEL,
            temperature=0.1,
            response_format={"type": "json_object"}
        )
        
        response_text = completion.choices[0].message.content.strip()
        
        # Parse output JSON
        data = json.loads(response_text)
        
        # Construct and validate SLMProfile
        return SLMProfile(
            hidden_skills=data.get("hidden_skills", []),
            responsibilities=data.get("responsibilities", []),
            project_domains=data.get("project_domains", []),
            skill_proficiency=data.get("skill_proficiency", {}),
            soft_skills=data.get("soft_skills", []),
            leadership_and_achievements=data.get("leadership_and_achievements", [])
        )
    except Exception as e:
        print(f"Error during SLM profile extraction: {str(e)}")
        # Provide a safe fallback if parser errors out
        return SLMProfile()
