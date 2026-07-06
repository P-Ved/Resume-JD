import json
import os
import re
from functools import cached_property
from typing import Any

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env"))


class GeminiClient:
    def __init__(self) -> None:
        self.api_key = "" if os.getenv("DISABLE_GEMINI") == "1" else os.getenv("GEMINI_API_KEY", "")
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
        if self.api_key:
            genai.configure(api_key=self.api_key)

    @cached_property
    def model(self):
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        return genai.GenerativeModel(self.model_name)

    def generate_text(self, prompt: str) -> str:
        response = self.model.generate_content(
            prompt,
            generation_config={"temperature": 0.2},
            request_options={"timeout": 20},
        )
        return getattr(response, "text", "") or ""

    def generate_json(self, prompt: str) -> dict[str, Any]:
        text = self.generate_text(prompt)
        return parse_json_object(text)

    def extract_skills(self, text: str, document_type: str) -> dict[str, Any]:
        prompt = f"""
Return ONLY valid JSON. Do not include markdown or prose.
Analyze this {document_type} and extract structured hiring information.
Perform semantic extraction, not keyword stuffing. Normalize equivalent technologies into standard names.
Do not hallucinate skills. Extract only skills that are explicitly mentioned or strongly implied.
Do not miss obvious equivalent technologies.
Separate technical skills from soft skills.
Technical skills are concrete tools, languages, frameworks, libraries, databases, cloud platforms, AI/ML methods, and engineering practices.
Soft skills are behavioral traits such as communication, collaboration, leadership, analytical thinking, ownership, adaptability, and problem solving.
For resumes, soft skills may be inferred from context, tone, and evidence such as leading work, explaining results, collaborating with teams, documenting work, analyzing problems, or coordinating with stakeholders.
Do not place soft skills in technical skill fields.
Do not treat a soft skill as equivalent to a technical requirement.

Semantic normalization examples:
- Large language model -> Large Language Models (LLMs)
- LLM -> Large Language Models (LLMs)
- LLM Integration -> Large Language Models (LLMs)
- HuggingFace -> Hugging Face Transformers
- Gemini API -> Google Gemini API
- ChromaDB -> Vector Database
- FAISS -> Vector Database
- Semantic Search -> Natural Language Processing (NLP)
- FastAPI -> REST API Development
- Prompt Engineering -> Generative AI
- TensorFlow -> Deep Learning
- Scikit-learn -> Machine Learning

Use this schema:
{{
  "technical_skills": [],
  "soft_skills": [],
  "frameworks": [],
  "libraries": [],
  "databases": [],
  "cloud": [],
  "programming_languages": [],
  "ai_ml_skills": [],
  "certifications": [],
  "experience_summary": "",
  "education": ""
}}

Text:
\"\"\"{text[:12000]}\"\"\"
"""
        return self.generate_json(prompt)

    def semantic_similarity(self, resume: str, job_description: str) -> float:
        prompt = f"""
Return ONLY JSON in this exact shape: {{"similarity": 0.0}}
Compare the resume and job description semantically for role fit.
Recognize equivalent technical wording, such as LLM and Large Language Models, and do not require exact word overlap.
Treat soft-skill alignment as a small supporting signal, not as a substitute for technical fit.
The similarity value must be a number from 0 to 1.

Resume:
\"\"\"{resume[:10000]}\"\"\"

Job Description:
\"\"\"{job_description[:10000]}\"\"\"
"""
        payload = self.generate_json(prompt)
        value = float(payload.get("similarity", 0))
        return max(0.0, min(1.0, value))

    def explanation(self, context: dict[str, Any]) -> dict[str, Any]:
        prompt = f"""
Return ONLY valid JSON. Do not include markdown.
Act as a Senior Technical Recruiter reviewing the resume.
Justify the provided score instead of simply listing keywords.
Do not change, recalculate, or invent the score. The score was already calculated in Python.
Do not overemphasize soft skills.
Mention soft skills only as a small supporting factor when the resume context clearly supports them.
Emphasize technical semantic equivalence, for example LLM matching Large Language Models, HuggingFace matching Hugging Face Transformers, and ChromaDB/FAISS matching Vector Database.
Do not say the candidate is weak simply because optional technologies are missing.
Generate only practical suggestions that address genuine gaps. Do not recommend learning technologies already present in the resume.
Treat internship experience as valid experience and AI projects as evidence of technical skill.
Certifications can strengthen the assessment slightly, but should not replace real experience.

The explanation must cover:
- Overall assessment
- Strongest matching technical skills
- Equivalent technologies that were recognized
- Relevant internship/project experience
- Important missing technical skills
- Optional missing skills, if any
- Practical recommendations

Use this schema:
{{
  "summary": "Recruiter-style assessment beginning with Overall Match Score: NN%.",
  "suggestions": ["Actionable suggestion 1", "Actionable suggestion 2"]
}}

Analysis data:
{json.dumps(context, indent=2)}
"""
        return self.generate_json(prompt)


def parse_json_object(text: str) -> dict[str, Any]:
    cleaned = (text or "").strip()
    cleaned = re.sub(r"^```(?:json)?|```$", "", cleaned, flags=re.IGNORECASE | re.MULTILINE).strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if not match:
        raise ValueError("Gemini did not return a JSON object")
    return json.loads(match.group(0))
