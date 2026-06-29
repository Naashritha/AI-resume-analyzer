import re
from typing import List, Dict, Any
from backend.schemas import NLPProfile, EducationEntry, ExperienceEntry

# Predefined list of common skills for keyword matching
COMMON_SKILLS = [
    # Programming Languages
    "python", "javascript", "typescript", "java", "c++", "c#", "go", "golang", "rust", "ruby", "php", "swift", "kotlin", "sql", "html", "css", "r", "scala",
    # Frameworks & Libraries
    "react", "angular", "vue", "next.js", "nextjs", "node.js", "nodejs", "express", "fastapi", "flask", "django", "spring", "spring boot", "laravel",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "keras", "opencv", "jquery", "bootstrap", "tailwind",
    # Cloud & DevOps
    "aws", "amazon web services", "azure", "gcp", "google cloud", "docker", "kubernetes", "k8s", "jenkins", "git", "github", "gitlab", "terraform", "ansible", "ci/cd", "cicd",
    # Databases & Cache
    "postgresql", "postgres", "mysql", "sqlite", "mongodb", "redis", "elasticsearch", "dynamodb", "oracle", "mssql",
    # Methodologies & Tools
    "agile", "scrum", "jira", "confluence", "git", "linux", "unix", "rest api", "graphql", "grpc", "microservices", "system design"
]

def preprocess_text(text: str) -> Dict[str, Any]:
    """
    Cleans text, tokenizes, and performs sentence splitting.
    """
    # Clean text: normalise whitespace
    cleaned = re.sub(r'\s+', ' ', text).strip()
    
    # Sentence splitting
    # Split by periods, question marks or exclamation marks followed by spaces and capital letters
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', cleaned)
    
    # Tokenization: simple lowercase word tokens
    tokens = re.findall(r'\b\w+\b', cleaned.lower())
    
    return {
        "cleaned_text": cleaned,
        "sentences": sentences,
        "tokens": tokens
    }

def extract_name(text: str) -> str:
    """
    Extracts name from the top of the resume.
    """
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    if not lines:
        return "Unknown Candidate"
        
    # Exclude common CV labels that look like Capitalized Words
    EXCLUDE_KEYWORDS = {
        "native", "speaker", "developer", "engineer", "resume", "summary", "curriculum", "vitae", "profile", 
        "languages", "certified", "scrum", "project", "manager", "architect", "lead", "senior", "junior", 
        "professional", "experience", "education", "skills", "contact", "about", "me", "hobbies", "interests", 
        "references", "english", "french", "german", "spanish", "portfolio", "phone", "mobile", "email", 
        "address", "page", "work", "history", "career", "objective", "skills", "certifications"
    }

    # Standard resumes put the name at the very top.
    # Exclude common headers if they appear in the first few lines
    for line in lines[:8]:  # Scan up to 8 lines
        # Ignore lines with email patterns, phone patterns, or common labels
        if "@" in line or any(p in line.lower() for p in ["phone", "mobile", "email", "address", "resume", "cv", "page"]):
            continue
        # Names are usually 2 to 4 words
        words = line.split()
        if 2 <= len(words) <= 4:
            if all(w[0].isupper() or w[0] in ['-', '\''] for w in words if w):
                # Ensure no common CV keywords exist in the parsed name line
                if not any(w.lower() in EXCLUDE_KEYWORDS for w in words):
                    return line
                 
    # Fallback to the first line if it doesn't contain exclusions
    if lines:
        first_words = lines[0].split()
        if not any(w.lower() in EXCLUDE_KEYWORDS for w in first_words):
            return lines[0]
            
    return "Candidate Profile"

def extract_contact_info(text: str) -> tuple:
    """
    Extracts email and phone number using RegEx.
    """
    # Email regex
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    emails = re.findall(email_pattern, text)
    email = emails[0] if emails else None
    
    # Phone regex - matches common formats like +1-555-555-5555, (555) 555-5555, etc.
    phone_pattern = r'(\+?\d{1,4}[-.\s]?\(?\d{1,3}\)?[-.\s]?\d{3,4}[-.\s]?\d{4})'
    phones = re.findall(phone_pattern, text)
    phone = phones[0].strip() if phones else None
    
    return email, phone

def extract_skills(tokens: List[str], text: str) -> List[str]:
    """
    Extracts skills by matching common keywords against tokenized/raw text.
    """
    found_skills = []
    text_lower = text.lower()
    
    # Check both word tokens and multi-word skills (like "spring boot" or "next.js")
    for skill in COMMON_SKILLS:
        if skill in text_lower:
            # For short skills like "r" or "go", ensure boundary matching
            if len(skill) <= 2:
                pattern = rf'\b{re.escape(skill)}\b'
                if re.search(pattern, text_lower):
                    found_skills.append(skill.upper() if len(skill) <= 3 else skill.title())
            else:
                found_skills.append(skill.upper() if len(skill) <= 3 else skill.title())
                
    # Normalize skill names
    normalized_skills = []
    for s in found_skills:
        if s.lower() == "nodejs": s = "Node.js"
        elif s.lower() == "nextjs": s = "Next.js"
        elif s.lower() == "cicd": s = "CI/CD"
        elif s.lower() == "aws": s = "AWS"
        elif s.lower() == "gcp": s = "GCP"
        elif s.lower() == "api": s = "REST API"
        normalized_skills.append(s)
        
    return sorted(list(set(normalized_skills)))

def extract_education(text: str) -> List[EducationEntry]:
    """
    Extracts education details using heuristic regex matches.
    """
    education_entries = []
    
    # Regular expressions for degree level
    degree_patterns = [
        (r'\b(B\.?S\.?|B\.?A\.?|B\.?Tech|B\.?E\.?|B\.?C\.?A\.?|Bachelor[s]?\s+of\s+\w+)\b', "Bachelor's"),
        (r'\b(M\.?S\.?|M\.?Tech|M\.?B\.?A\.?|M\.?C\.?A\.?|Master[s]?\s+of\s+\w+)\b', "Master's"),
        (r'\b(Ph\.?D\.?|Doctorate|Doctor\s+of\s+\w+)\b', "PhD"),
    ]
    
    # Look for universities or colleges
    edu_kw_pattern = r'([A-Za-z\s,.-]+(University|College|Institute|School|Academy)[A-Za-z\s,.-]*)'
    
    # Years regex (e.g. 2015 - 2019, 2018)
    year_pattern = r'\b(20\d{2}|19\d{2})\b'
    
    lines = text.split('\n')
    for i, line in enumerate(lines):
        # If line contains university/college
        school_match = re.search(edu_kw_pattern, line, re.IGNORECASE)
        if school_match:
            school = school_match.group(0).strip()
            degree = None
            year = None
            
            # Search nearby lines (+/- 2 lines) for degree and year
            context_lines = lines[max(0, i-2):min(len(lines), i+3)]
            context_text = " ".join(context_lines)
            
            for pattern, deg_name in degree_patterns:
                m = re.search(pattern, context_text, re.IGNORECASE)
                if m:
                    degree = deg_name
                    # Try to capture full text, e.g. "Bachelor of Science in Computer Science"
                    full_deg = re.search(rf'({re.escape(m.group(0))}[A-Za-z\s,]+)', context_text, re.IGNORECASE)
                    if full_deg:
                        degree = full_deg.group(0).strip()
                    break
            
            year_matches = re.findall(year_pattern, context_text)
            if year_matches:
                # If there are two years, format as Range, otherwise single year
                if len(year_matches) >= 2:
                    year = f"{year_matches[0]} - {year_matches[1]}"
                else:
                    year = year_matches[0]
                    
            education_entries.append(EducationEntry(
                degree=degree or "Degree / Major",
                institution=school,
                year=year or "N/A"
            ))
            
    # Remove duplicate entries based on school name
    seen_schools = set()
    unique_edu = []
    for edu in education_entries:
        if edu.institution.lower() not in seen_schools:
            seen_schools.add(edu.institution.lower())
            unique_edu.append(edu)
            
    return unique_edu

def extract_years_and_companies(text: str) -> tuple:
    """
    Extracts years of experience and target companies.
    """
    years = 0.0
    companies = []
    
    # Look for patterns like "5 years", "3.5 years", "10+ years"
    exp_pattern = r'\b(\d+(?:\.\d+)?)\+?\s*years?\b'
    exp_matches = re.findall(exp_pattern, text.lower())
    if exp_matches:
        # Take the maximum found as heuristic or first major one
        parsed_years = [float(y) for y in exp_matches]
        years = max(parsed_years) if parsed_years else 0.0
        
    # Common company keywords
    company_suffix_pattern = r'\b([A-Z][a-zA-Z0-9\s,&]+ (?:LLC|Inc\.|Corp\.|Corporation|Ltd\.|Limited|Co\.|Technologies|Solutions))\b'
    suffix_matches = re.findall(company_suffix_pattern, text)
    for match in suffix_matches:
        clean_comp = match.strip()
        if len(clean_comp.split()) <= 4:
            companies.append(clean_comp)
            
    # Experience entries parsed from text blocks
    experience_entries = []
    
    # Split text into sections
    sections = re.split(r'\b(Experience|Work Experience|Employment History|Professional Experience|History)\b', text, flags=re.IGNORECASE)
    if len(sections) > 2:
        # The section content is after the match header
        exp_section = ""
        for k in range(1, len(sections), 2):
            if sections[k].lower() in ["experience", "work experience", "employment history", "professional experience"]:
                exp_section += sections[k+1]
                
        # Parse lines in experience section
        exp_lines = [line.strip() for line in exp_section.split('\n') if line.strip()]
        for line in exp_lines[:15]:  # Limit to top items
            # Look for lines containing roles and duration
            # Standard duration match (e.g., 2018 - 2021, Jan 2019 - Present)
            date_range_match = re.search(r'\b(19\d{2}|20\d{2}|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b.*\b(20\d{2}|Present|Current)\b', line, re.IGNORECASE)
            if date_range_match:
                # Heuristically parse company & role around it
                # Company is often capitalization
                words = line.split()
                # Dummy parse: let's save what we can
                role_match = re.search(r'\b(Software Engineer|Developer|Analyst|Consultant|Manager|Director|Lead|Architect|Designer)\b', line, re.IGNORECASE)
                role = role_match.group(0) if role_match else "Professional Role"
                
                company_match = re.sub(rf'({re.escape(date_range_match.group(0))}|{re.escape(role) if role_match else ""})', '', line).strip()
                company_clean = re.sub(r'[^a-zA-Z\s]', '', company_match).strip()
                
                if company_clean and len(company_clean.split()) <= 4:
                    companies.append(company_clean)
                    experience_entries.append(ExperienceEntry(
                        company=company_clean,
                        role=role,
                        duration=date_range_match.group(0)
                    ))
                    
    # Clean and unique list of companies
    unique_companies = []
    for c in companies:
        c_clean = re.sub(r'^\W+|\W+$', '', c).strip()
        if c_clean and len(c_clean) > 2 and c_clean not in unique_companies:
            unique_companies.append(c_clean)
            
    # Calculate years if not explicitly found in text
    if years == 0.0 and experience_entries:
        # Heuristic: calculate based on experience entries
        total_months = 0
        for entry in experience_entries:
            dur = entry.duration
            # Extract years
            years_found = re.findall(r'\b(20\d{2}|19\d{2})\b', dur)
            if len(years_found) == 2:
                total_months += (int(years_found[1]) - int(years_found[0])) * 12
            elif len(years_found) == 1 and "present" in dur.lower():
                from datetime import date
                current_year = date.today().year
                total_months += (current_year - int(years_found[0])) * 12
        if total_months > 0:
            years = round(total_months / 12, 1)

    # Let's ensure experience entries is populated if empty
    if not experience_entries:
        # Fallback dummy entry if none detected but years exist
        if years > 0:
            experience_entries.append(ExperienceEntry(
                company=unique_companies[0] if unique_companies else "Company",
                role="Experienced Professional",
                duration=f"{int(years)} years"
            ))

    return years, unique_companies[:5], experience_entries

def extract_certifications_and_projects(text: str) -> tuple:
    """
    Extracts certifications and projects.
    """
    certs = []
    projects = []
    
    # Common Certifications Regex/Keywords
    cert_keywords = [
        "PMP", "Project Management Professional", "AWS Certified", "AWS Solutions Architect", "AWS Developer",
        "Certified ScrumMaster", "CSM", "CISSP", "CCNA", "Google Cloud Certified", "Azure Fundamentals"
    ]
    for cert in cert_keywords:
        if cert.lower() in text.lower():
            certs.append(cert)
            
    # Regex search for lines with "certified", "certification", etc.
    lines = text.split('\n')
    for line in lines:
        if "certifi" in line.lower() and len(line.strip()) < 100:
            clean_cert = re.sub(r'^(certifications|certification|certified|cert):\s*', '', line, flags=re.IGNORECASE).strip()
            if clean_cert and clean_cert not in certs and len(clean_cert) > 5:
                # Extract capitalized words
                certs.append(clean_cert)
                
    # Project section extraction
    proj_section = ""
    proj_matches = re.split(r'\b(Projects|Academic Projects|Personal Projects|Key Projects)\b', text, flags=re.IGNORECASE)
    if len(proj_matches) > 2:
        for k in range(1, len(proj_matches), 2):
            proj_section += proj_matches[k+1]
            
    if proj_section:
        # Extract bullet points from projects section
        bullets = re.findall(r'(?:^|\n)\s*[-•*]\s*(.*?)(?=\n\s*[-•*]|$)', proj_section, re.DOTALL)
        for bullet in bullets[:5]:
            clean_bullet = bullet.strip().replace('\n', ' ')
            if len(clean_bullet) > 15 and len(clean_bullet) < 150:
                projects.append(clean_bullet)
    
    # If no projects section, look for lines with "project" keyword
    if not projects:
        for line in lines:
            if "project" in line.lower() and len(line.strip()) < 100 and len(line.strip()) > 15:
                projects.append(line.strip())
                if len(projects) >= 4:
                    break
                    
    return certs[:5], projects[:5]

def extract_nlp_profile(text: str) -> NLPProfile:
    """
    Runs the entire NLP parsing and returns a structured NLPProfile model.
    """
    preprocessed = preprocess_text(text)
    tokens = preprocessed["tokens"]
    
    name = extract_name(text)
    email, phone = extract_contact_info(text)
    skills = extract_skills(tokens, text)
    education = extract_education(text)
    years, companies, experience = extract_years_and_companies(text)
    certs, projects = extract_certifications_and_projects(text)
    
    return NLPProfile(
        name=name,
        email=email,
        phone=phone,
        skills=skills,
        education=education,
        experience=experience,
        certifications=certs,
        projects=projects,
        companies=companies,
        years_of_experience=years
    )
