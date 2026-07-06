import importlib.util
import math
import os
import re
from typing import Any

from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from services.gemini_client import GeminiClient
from services.skills import (
    OPTIONAL_SKILLS,
    build_fallback_profile,
    extract_technical_skills,
    flatten_ai_skills,
    is_soft_skill,
    keyword_extract_skills,
)
from utils.text import normalize_skill, unique_sorted


def analyze_match(resume_text: str, jd_text: str, gemini: GeminiClient) -> dict[str, Any]:
    resume_profile = extract_profile_with_fallback(gemini, resume_text, "resume")
    jd_profile = extract_profile_with_fallback(gemini, jd_text, "job description")
    resume_skills = extract_technical_skills(resume_profile) or technical_only(flatten_ai_skills(resume_profile))
    jd_skills = extract_technical_skills(jd_profile) or technical_only(flatten_ai_skills(jd_profile))
    matched, missing, additional = compare_skills(resume_skills, jd_skills)
    matched_soft_skills, missing_soft_skills = compare_soft_skills(resume_profile, jd_profile)

    skill_score = technical_skill_match_score(matched, jd_skills, resume_profile)
    semantic = semantic_similarity_with_fallback(gemini, resume_text, jd_text)
    experience = experience_match(resume_text, jd_text)
    education = education_match(resume_text, jd_text)

    final_score = clamp_score(
        0.70 * skill_score
        + 0.20 * experience
        + 0.10 * education
    )

    optional_missing = [skill for skill in missing if is_optional_skill(skill)]
    important_missing = [skill for skill in missing if not is_optional_skill(skill)]
    context = {
        "score": final_score,
        "technical_skill_match": skill_score,
        "matched_skills": matched,
        "missing_skills": missing,
        "important_missing_skills": important_missing,
        "optional_missing_skills": optional_missing,
        "additional_skills": additional,
        "matched_soft_skills": matched_soft_skills,
        "missing_soft_skills": missing_soft_skills,
        "soft_skill_weight_note": "Soft skills are inferred from resume context when possible and are not part of the primary technical score.",
        "semantic_similarity": round(semantic, 2),
        "experience_match": experience,
        "education_match": education,
        "resume_profile": resume_profile,
        "job_profile": jd_profile,
    }
    explanation = explanation_with_fallback(gemini, context)

    return {
        **context,
        "summary": explanation["summary"],
        "suggestions": explanation["suggestions"],
        "resume_skills": resume_skills,
        "job_skills": jd_skills,
        "resume_extracted_profile": resume_profile,
        "job_extracted_profile": jd_profile,
    }


def extract_profile_with_fallback(gemini: GeminiClient, text: str, document_type: str) -> dict[str, Any]:
    try:
        payload = gemini.extract_skills(text, document_type)
        if extract_technical_skills(payload) or flatten_ai_skills(payload):
            return payload
    except Exception:
        pass
    return build_fallback_profile(text)


def extract_skills_with_fallback(gemini: GeminiClient, text: str, document_type: str) -> list[str]:
    try:
        payload = gemini.extract_skills(text, document_type)
        skills = flatten_ai_skills(payload)
        return skills or keyword_extract_skills(text)
    except Exception:
        return keyword_extract_skills(text)


def technical_only(skills: list[str]) -> list[str]:
    return unique_sorted(skill for skill in skills if not is_soft_skill(skill))


def compare_skills(resume_skills: list[str], jd_skills: list[str]) -> tuple[list[str], list[str], list[str]]:
    matched: list[str] = []
    missing: list[str] = []
    resume_norm = {normalize_skill(skill): skill for skill in resume_skills}
    matched_resume_norms: set[str] = set()

    for jd_skill in jd_skills:
        jd_norm = normalize_skill(jd_skill)
        best_norm = ""
        best_score = 0
        for candidate in resume_norm:
            score = fuzz.token_set_ratio(jd_norm, candidate)
            if score > best_score:
                best_score = score
                best_norm = candidate
        if jd_norm in resume_norm:
            matched.append(jd_skill)
            matched_resume_norms.add(jd_norm)
        elif best_score >= 86:
            matched.append(jd_skill)
            matched_resume_norms.add(best_norm)
        else:
            missing.append(jd_skill)

    matched_norms = {normalize_skill(skill) for skill in matched}
    additional = [
        skill
        for skill in resume_skills
        if normalize_skill(skill) not in matched_norms and normalize_skill(skill) not in matched_resume_norms
    ]
    return unique_sorted(matched), unique_sorted(missing), unique_sorted(additional)


def compare_soft_skills(resume_profile: dict[str, Any], jd_profile: dict[str, Any]) -> tuple[list[str], list[str]]:
    resume_soft = [str(skill) for skill in resume_profile.get("soft_skills", []) if skill]
    jd_soft = [str(skill) for skill in jd_profile.get("soft_skills", []) if skill]
    if not jd_soft:
        return unique_sorted(resume_soft), []

    matched: list[str] = []
    missing: list[str] = []
    resume_norm = {normalize_skill(skill) for skill in resume_soft}
    for skill in jd_soft:
        skill_norm = normalize_skill(skill)
        best_score = max((fuzz.token_set_ratio(skill_norm, candidate) for candidate in resume_norm), default=0)
        if skill_norm in resume_norm or best_score >= 88:
            matched.append(skill)
        else:
            missing.append(skill)
    return unique_sorted(matched), unique_sorted(missing)


def technical_skill_match_score(matched: list[str], jd_skills: list[str], resume_profile: dict[str, Any]) -> int:
    matched_norm = {normalize_skill(skill) for skill in matched}
    required = [skill for skill in jd_skills if not is_optional_skill(skill) and not is_soft_skill(skill)]
    optional = [skill for skill in jd_skills if is_optional_skill(skill) and not is_soft_skill(skill)]

    if required:
        required_score = ratio_score(required, matched_norm)
        optional_score = ratio_score(optional, matched_norm) if optional else 100
        score = 0.90 * required_score + 0.10 * optional_score
    elif optional:
        score = 70 + 30 * (ratio_score(optional, matched_norm) / 100)
    else:
        score = 85

    certifications = resume_profile.get("certifications", [])
    if isinstance(certifications, list) and certifications and matched:
        score += 3
    return clamp_score(score)


def ratio_score(skills: list[str], matched_norm: set[str]) -> int:
    if not skills:
        return 100
    hits = sum(1 for skill in skills if normalize_skill(skill) in matched_norm)
    return round((hits / len(skills)) * 100)


def is_optional_skill(skill: str) -> bool:
    skill_norm = normalize_skill(skill)
    return any(skill_norm == normalize_skill(optional) for optional in OPTIONAL_SKILLS)


def semantic_similarity_with_fallback(gemini: GeminiClient, resume_text: str, jd_text: str) -> float:
    try:
        return gemini.semantic_similarity(resume_text, jd_text)
    except Exception:
        return local_semantic_similarity(resume_text, jd_text)


def local_semantic_similarity(resume_text: str, jd_text: str) -> float:
    if os.getenv("USE_SENTENCE_TRANSFORMERS", "1") == "1" and importlib.util.find_spec("sentence_transformers"):
        try:
            from sentence_transformers import SentenceTransformer

            model = SentenceTransformer("all-MiniLM-L6-v2")
            vectors = model.encode([resume_text, jd_text])
            return float(cosine_similarity([vectors[0]], [vectors[1]])[0][0])
        except Exception:
            pass

    try:
        matrix = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform([resume_text, jd_text])
        return float(cosine_similarity(matrix[0], matrix[1])[0][0])
    except Exception:
        resume_terms = set(normalize_skill(resume_text).split())
        jd_terms = set(normalize_skill(jd_text).split())
        if not resume_terms or not jd_terms:
            return 0.0
        return len(resume_terms & jd_terms) / len(resume_terms | jd_terms)


def experience_match(resume_text: str, jd_text: str) -> int:
    resume_years = max_years(resume_text)
    required_years = max_years(jd_text)
    jd_lower = (jd_text or "").lower()
    lower_resume = (resume_text or "").lower()
    has_valid_entry_experience = any(
        term in lower_resume
        for term in ["intern", "internship", "project", "freelance", "capstone", "rag", "llm", "ai application"]
    )
    is_entry_level = bool(
        re.search(r"\b0\s*[-–—to]+\s*1\s*(?:years|yrs|year)\b", jd_lower, re.I)
        or "0-1 years" in jd_lower
        or "0–1 years" in jd_lower
        or "internship, academic projects, or personal ai projects are acceptable" in jd_lower
        or "intern" in jd_lower
    )
    if is_entry_level and has_valid_entry_experience:
        return 100
    if required_years <= 0:
        return 90 if resume_years > 0 or has_valid_entry_experience else 80
    if resume_years >= required_years:
        return 100
    if has_valid_entry_experience:
        return max(70, clamp_score((resume_years / required_years) * 100))
    return clamp_score((resume_years / required_years) * 100)


def education_match(resume_text: str, jd_text: str) -> int:
    jd_degrees = degree_terms(jd_text)
    if not jd_degrees:
        return 85
    resume_degrees = degree_terms(resume_text)
    if jd_degrees & resume_degrees:
        return 100
    if any(term in resume_text.lower() for term in ["degree", "university", "college", "bachelor", "master"]):
        return 75
    return 45


def max_years(text: str) -> float:
    values = [float(value) for value in re.findall(r"(\d{1,2})\+?\s*(?:years|yrs)\b", text or "", re.I)]
    return max(values, default=0.0)


def degree_terms(text: str) -> set[str]:
    lower = (text or "").lower()
    terms = set()
    mapping = {
        "bachelor": ["bachelor", "b.tech", "b.e.", "bs ", "bsc"],
        "master": ["master", "m.tech", "ms ", "msc", "mba"],
        "phd": ["phd", "ph.d", "doctorate"],
        "computer science": ["computer science", "cs degree"],
    }
    for canonical, variants in mapping.items():
        if any(variant in lower for variant in variants):
            terms.add(canonical)
    return terms


def explanation_with_fallback(gemini: GeminiClient, context: dict[str, Any]) -> dict[str, Any]:
    try:
        payload = gemini.explanation(context)
        summary = str(payload.get("summary", "")).strip()
        suggestions = payload.get("suggestions", [])
        if summary and isinstance(suggestions, list):
            return {"summary": summary, "suggestions": [str(item) for item in suggestions][:8]}
    except Exception:
        pass

    missing = context.get("important_missing_skills") or context.get("missing_skills", [])
    optional_missing = context.get("optional_missing_skills", [])
    matched = context.get("matched_skills", [])
    summary = (
        f"Overall Match Score: {context['score']}%. "
        f"The candidate matches {len(matched)} relevant technical skills"
        + (f" including {', '.join(matched[:5])}. " if matched else ". ")
        + (
            f"Important missing skills such as {', '.join(missing[:5])} reduce the match. "
            if missing
            else "No major required skill gaps were detected. "
        )
        + (
            f"Optional gaps such as {', '.join(optional_missing[:5])} only slightly affect the score. "
            if optional_missing
            else ""
        )
        + "Relevant internship, project, certification, and education evidence were considered with recruiter-style weighting."
    )
    suggestions = build_suggestions(missing, optional_missing, context.get("matched_skills", []))
    return {"summary": summary, "suggestions": suggestions}


def build_suggestions(missing: list[str], optional_missing: list[str] | None = None, present: list[str] | None = None) -> list[str]:
    present_norm = {normalize_skill(skill) for skill in present or []}
    suggestions = [
        f"Learn or highlight {skill}"
        for skill in missing[:5]
        if normalize_skill(skill) not in present_norm and not is_soft_skill(skill)
    ]
    for skill in optional_missing or []:
        if normalize_skill(skill) not in present_norm and not is_soft_skill(skill):
            suggestion = optional_skill_suggestion(skill)
            if suggestion:
                suggestions.append(suggestion)
    defaults = [
        "Add measurable achievements with metrics and outcomes",
        "Mention relevant GitHub or portfolio projects",
        "Improve resume keyword optimization for the target role",
        "Highlight REST API development more explicitly when it applies",
        "Mention production deployments if available",
    ]
    return (suggestions + defaults)[:8]


def optional_skill_suggestion(skill: str) -> str | None:
    normalized = normalize_skill(skill)
    suggestion_map = {
        "docker": "Learn Docker for packaging and deployment",
        "aws": "Gain exposure to AWS or Google Cloud deployment",
        "google cloud": "Gain exposure to AWS or Google Cloud deployment",
        "linux": "Practice basic Linux commands used in deployment workflows",
        "streamlit": "Try Streamlit or Gradio for quick AI demos",
        "gradio": "Try Streamlit or Gradio for quick AI demos",
        "postgresql": "Mention PostgreSQL or MongoDB experience if available",
        "mongodb": "Mention PostgreSQL or MongoDB experience if available",
        "react": "Highlight React experience if the project includes a frontend",
    }
    return suggestion_map.get(normalized)


def clamp_score(value: float) -> int:
    if math.isnan(value):
        return 0
    return max(0, min(100, int(round(value))))
