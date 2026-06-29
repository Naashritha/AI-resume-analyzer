from backend.schemas import NLPProfile, SLMProfile, MergedProfile

def merge_profiles(nlp_profile: NLPProfile, slm_profile: SLMProfile) -> MergedProfile:
    """
    Merges NLPProfile and SLMProfile structures into a single comprehensive MergedProfile model.
    """
    personal_info = {
        "name": nlp_profile.name,
        "email": nlp_profile.email,
        "phone": nlp_profile.phone
    }
    
    # Union of all skills
    all_skills_set = set(s.strip() for s in nlp_profile.skills)
    all_skills_set.update(s.strip() for s in slm_profile.hidden_skills)
    
    # Merge and update skill proficiency levels
    # If a skill was extracted by NLP but not in SLM's mapping, give it a default "Intermediate"
    skill_proficiency = dict(slm_profile.skill_proficiency)
    for skill in nlp_profile.skills:
        if skill not in skill_proficiency:
            # Check for case-insensitive matching
            match_found = False
            for k in list(skill_proficiency.keys()):
                if k.lower() == skill.lower():
                    match_found = True
                    break
            if not match_found:
                skill_proficiency[skill] = "Intermediate"
                
    return MergedProfile(
        personal_info=personal_info,
        skills_nlp=nlp_profile.skills,
        skills_slm_implicit=slm_profile.hidden_skills,
        all_skills=sorted(list(all_skills_set)),
        education=nlp_profile.education,
        experience=nlp_profile.experience,
        companies=nlp_profile.companies,
        years_of_experience=nlp_profile.years_of_experience,
        certifications=nlp_profile.certifications,
        projects=nlp_profile.projects,
        project_domains=slm_profile.project_domains,
        responsibilities=slm_profile.responsibilities,
        skill_proficiency=skill_proficiency,
        soft_skills=slm_profile.soft_skills,
        leadership_and_achievements=slm_profile.leadership_and_achievements
    )
