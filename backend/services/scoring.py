import re
import numpy as np
from typing import List, Set
from backend.config import EMBEDDING_MODEL_NAME, EMBEDDING_FALLBACK_NAME
from backend.services.nlp_extractor import COMMON_SKILLS, preprocess_text

# Cached embedding model to avoid reloading on every request
_model_instance = None

def get_embedding_model():
    """
    Lazily loads the SentenceTransformer embedding model.
    Falls back to a smaller model if memory/loading constraints occur.
    """
    global _model_instance
    if _model_instance is not None:
        return _model_instance

    try:
        from sentence_transformers import SentenceTransformer
        print(f"Loading primary embedding model: {EMBEDDING_MODEL_NAME}...")
        # nomic-embed-text-v1.5 requires trust_remote_code=True
        _model_instance = SentenceTransformer(EMBEDDING_MODEL_NAME, trust_remote_code=True)
        print("Model loaded successfully.")
    except Exception as e:
        print(f"Error loading {EMBEDDING_MODEL_NAME}: {str(e)}")
        try:
            from sentence_transformers import SentenceTransformer
            print(f"Attempting fallback to model: {EMBEDDING_FALLBACK_NAME}...")
            _model_instance = SentenceTransformer(EMBEDDING_FALLBACK_NAME)
            print("Fallback model loaded successfully.")
        except Exception as fe:
            print(f"Failed loading fallback model: {str(fe)}. Embedding scoring will use fallback text overlap.")
            _model_instance = None
            
    return _model_instance

def calculate_embeddings_similarity(text1: str, text2: str) -> float:
    """
    Computes cosine similarity between two texts using the loaded embedding model.
    """
    model = get_embedding_model()
    if model is None:
        # Fallback to Jaccard similarity if embedding model failed to load
        return calculate_jaccard_similarity(text1, text2)
        
    try:
        # Nomic-embed-text recommends prefixing document/query search
        # We will embed both and compute similarity
        embeddings = model.encode([f"search_document: {text1}", f"search_document: {text2}"])
        v1, v2 = embeddings[0], embeddings[1]
        
        dot_product = np.dot(v1, v2)
        norm_v1 = np.linalg.norm(v1)
        norm_v2 = np.linalg.norm(v2)
        
        if norm_v1 == 0 or norm_v2 == 0:
            return 0.0
            
        similarity = float(dot_product / (norm_v1 * norm_v2))
        # Normalise similarity (which is between -1 and 1, though mostly positive) to 0-100 range
        score = max(0.0, min(100.0, (similarity + 1) / 2 * 100))
        return round(score, 1)
    except Exception as e:
        print(f"Error computing embedding similarity: {str(e)}")
        return calculate_jaccard_similarity(text1, text2)

def calculate_jaccard_similarity(text1: str, text2: str) -> float:
    """
    Token-based Jaccard similarity fallback.
    """
    words1 = set(re.findall(r'\b\w+\b', text1.lower()))
    words2 = set(re.findall(r'\b\w+\b', text2.lower()))
    if not words1 or not words2:
        return 0.0
    intersection = words1.intersection(words2)
    union = words1.union(words2)
    return round((len(intersection) / len(union)) * 100, 1)

def extract_skills_from_text(text: str) -> Set[str]:
    """
    Extracts skill keywords from any arbitrary text block.
    """
    found_skills = set()
    text_lower = text.lower()
    for skill in COMMON_SKILLS:
        if skill in text_lower:
            if len(skill) <= 2:
                pattern = rf'\b{re.escape(skill)}\b'
                if re.search(pattern, text_lower):
                    found_skills.add(skill.lower())
            else:
                found_skills.add(skill.lower())
    return found_skills

def calculate_nlp_score(candidate_skills: List[str], jd_text: str) -> float:
    """
    Computes an NLP Score (0-100) based on keyword match percentage.
    """
    jd_skills = extract_skills_from_text(jd_text)
    if not jd_skills:
        return 80.0  # Base line score if JD specifies no standard skills
        
    candidate_skills_lower = {s.lower() for s in candidate_skills}
    matched_skills = candidate_skills_lower.intersection(jd_skills)
    
    # Keyword overlap ratio
    ratio = len(matched_skills) / len(jd_skills)
    score = ratio * 100
    
    # Cap between 0 and 100
    return round(max(0.0, min(100.0, score)), 1)

def compute_scores(resume_text: str, jd_text: str, candidate_skills: List[str], nlp_weight: float = 0.4, slm_weight: float = 0.6) -> tuple:
    """
    Computes:
    - NLP Score (keyword matching)
    - SLM Score (semantic similarity via embeddings)
    - Final Score = nlp_weight * NLP Score + slm_weight * SLM Score
    """
    nlp_score = calculate_nlp_score(candidate_skills, jd_text)
    slm_score = calculate_embeddings_similarity(resume_text, jd_text)
    
    # Weighted final score formula
    final_score = nlp_weight * nlp_score + slm_weight * slm_score
    
    return round(nlp_score, 1), round(slm_score, 1), round(final_score, 1)
