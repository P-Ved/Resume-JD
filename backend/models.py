from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    resume_text: str = Field(default="")
    job_description: str = Field(default="")


class AnalyzeResponse(BaseModel):
    score: int
    matched_skills: list[str]
    missing_skills: list[str]
    additional_skills: list[str]
    semantic_similarity: float
    experience_match: int
    education_match: int
    summary: str
    suggestions: list[str]
    resume_profile: dict
    job_profile: dict
