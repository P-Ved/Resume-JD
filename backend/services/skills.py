from rapidfuzz import fuzz

from utils.text import normalize_skill, unique_sorted


SKILL_DICTIONARY: list[str] = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "SQL",
    "HTML", "CSS", "React", "Vue", "Angular", "Node.js", "Express", "FastAPI",
    "REST API Development",
    "Django", "Flask", "Spring Boot", "TailwindCSS", "Redux", "Next.js", "Vite",
    "Pandas", "NumPy", "scikit-learn", "TensorFlow", "PyTorch", "Keras", "spaCy",
    "NLTK", "OpenCV", "Hugging Face", "Hugging Face Transformers", "Sentence Transformers", "LangChain", "RAG",
    "LangGraph", "Google Gemini API", "Prompt Engineering", "Semantic Search",
    "ChromaDB", "FAISS", "Pinecone", "Vector Database", "LLM", "Large Language Models (LLMs)",
    "NLP", "Natural Language Processing (NLP)", "Machine Learning", "Deep Learning",
    "Generative AI", "OpenAI API", "Data Science",
    "MySQL", "PostgreSQL", "MongoDB", "SQLite", "Redis", "Elasticsearch", "Snowflake",
    "AWS", "Azure", "Google Cloud", "GCP", "Firebase", "Docker", "Kubernetes", "Streamlit", "Gradio",
    "Jenkins", "GitHub Actions", "CI/CD", "Linux", "Git", "REST API", "GraphQL",
    "Microservices", "Agile", "Scrum", "Unit Testing", "Pytest", "Jest", "Cypress",
    "Selenium", "Tableau", "Power BI", "Excel", "ETL", "Airflow", "Spark", "Kafka",
    "Problem Solving", "Communication", "Leadership", "Collaboration", "Analytical Thinking",
    "Project Management", "Stakeholder Management", "AWS Certified Cloud Practitioner",
    "AWS Solutions Architect", "Azure Fundamentals", "Google Professional Data Engineer",
]

SOFT_SKILLS = {
    "Problem Solving",
    "Communication",
    "Leadership",
    "Collaboration",
    "Analytical Thinking",
    "Project Management",
    "Stakeholder Management",
    "Teamwork",
    "Ownership",
    "Adaptability",
}

SOFT_SKILL_SIGNALS = {
    "Communication": [
        "presented",
        "documented",
        "stakeholder",
        "client",
        "cross functional",
        "explained",
        "reported",
    ],
    "Collaboration": [
        "collaborated",
        "team",
        "worked with",
        "paired",
        "cross functional",
        "coordinated",
    ],
    "Analytical Thinking": [
        "analyzed",
        "optimized",
        "debugged",
        "evaluated",
        "measured",
        "insights",
        "root cause",
    ],
    "Problem Solving": [
        "solved",
        "improved",
        "reduced",
        "automated",
        "implemented",
        "troubleshot",
        "resolved",
    ],
    "Leadership": [
        "led",
        "mentored",
        "owned",
        "managed",
        "guided",
    ],
}

SKILL_ALIASES = {
    "js": "JavaScript",
    "ts": "TypeScript",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "sklearn": "scikit-learn",
    "gcp": "Google Cloud",
    "amazon web services": "AWS",
    "k8s": "Kubernetes",
    "gh actions": "GitHub Actions",
    "rest": "REST API Development",
    "rest api": "REST API Development",
    "api development": "REST API Development",
    "rest api development": "REST API Development",
    "fastapi": "REST API Development",
    "llm": "Large Language Models (LLMs)",
    "llms": "Large Language Models (LLMs)",
    "large language model": "Large Language Models (LLMs)",
    "large language models": "Large Language Models (LLMs)",
    "huggingface": "Hugging Face Transformers",
    "hugging face": "Hugging Face Transformers",
    "gemini api": "Google Gemini API",
    "google gemini": "Google Gemini API",
    "chromadb": "Vector Database",
    "chroma db": "Vector Database",
    "faiss": "Vector Database",
    "pinecone": "Vector Database",
    "semantic search": "Natural Language Processing (NLP)",
    "nlp": "Natural Language Processing (NLP)",
    "prompt engineering": "Generative AI",
    "openai api": "OpenAI API",
    "tensorflow": "Deep Learning",
    "scikit learn": "Machine Learning",
    "scikit-learn": "Machine Learning",
}

OPTIONAL_SKILLS = {
    "Docker",
    "AWS",
    "Google Cloud",
    "Linux",
    "React",
    "MongoDB",
    "PostgreSQL",
    "Streamlit",
    "Gradio",
    "Kubernetes",
    "Agile",
    "Scrum",
    "Data Science",
}

TECHNICAL_PROFILE_KEYS = {
    "technical_skills",
    "frameworks",
    "libraries",
    "databases",
    "cloud",
    "programming_languages",
    "ai_ml_skills",
}


def keyword_extract_skills(text: str) -> list[str]:
    haystack = f" {normalize_skill(text)} "
    found: list[str] = []
    for skill in SKILL_DICTIONARY:
        if is_soft_skill(skill):
            continue
        needle = normalize_skill(skill)
        if f" {needle} " in haystack or should_fuzzy_match(needle, haystack):
            found.append(canonical_skill(skill))
    for alias, canonical in SKILL_ALIASES.items():
        if f" {alias} " in haystack:
            found.append(canonical_skill(canonical))
    return unique_sorted(found)


def should_fuzzy_match(needle: str, haystack: str) -> bool:
    if len(needle) <= 5:
        return False
    return fuzz.partial_ratio(needle, haystack) >= 94


def keyword_extract_soft_skills(text: str) -> list[str]:
    haystack = f" {normalize_skill(text)} "
    found: list[str] = []
    for skill in SOFT_SKILLS:
        needle = normalize_skill(skill)
        if f" {needle} " in haystack:
            found.append(skill)
            continue
        signals = SOFT_SKILL_SIGNALS.get(skill, [])
        if any(normalize_skill(signal) in haystack for signal in signals):
            found.append(skill)
    return unique_sorted(found)


def flatten_ai_skills(payload: dict) -> list[str]:
    values: list[str] = []
    for key, value in payload.items():
        if isinstance(value, list):
            values.extend(canonical_skill(str(item)) for item in value if item)
        elif isinstance(value, str) and key != "raw":
            values.append(canonical_skill(value))
    return unique_sorted(values)


def canonical_skill(skill: str) -> str:
    normalized = normalize_skill(skill)
    if normalized in SKILL_ALIASES:
        return SKILL_ALIASES[normalized]
    for alias, canonical in SKILL_ALIASES.items():
        if normalize_skill(alias) == normalized:
            return canonical
    return skill.strip()


def is_soft_skill(skill: str) -> bool:
    normalized = normalize_skill(skill)
    return any(normalized == normalize_skill(soft_skill) for soft_skill in SOFT_SKILLS)


def extract_technical_skills(payload: dict) -> list[str]:
    values: list[str] = []
    for key in TECHNICAL_PROFILE_KEYS:
        items = payload.get(key, [])
        if isinstance(items, list):
            values.extend(canonical_skill(str(item)) for item in items if item and not is_soft_skill(str(item)))
    return unique_sorted(values)


def build_fallback_profile(text: str) -> dict:
    skills = keyword_extract_skills(text)
    return {
        "technical_skills": skills,
        "soft_skills": keyword_extract_soft_skills(text),
        "frameworks": [],
        "libraries": [],
        "databases": [],
        "cloud": [],
        "programming_languages": [],
        "ai_ml_skills": [],
        "certifications": [],
        "experience_summary": "",
        "education": "",
    }
