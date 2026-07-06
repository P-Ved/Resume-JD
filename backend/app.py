from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from models import AnalyzeResponse
from services.gemini_client import GeminiClient
from services.matcher import analyze_match
from services.parser import parse_job_description, parse_resume, read_upload_text

import os

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))

app = FastAPI(
    title="Resume-JD Matcher API",
    version="1.0.0",
    description="AI-powered resume and job description matching with Gemini and robust local fallbacks.",
)

origins = [origin.strip() for origin in os.getenv("BACKEND_CORS_ORIGINS", "").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

gemini = GeminiClient()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    request: Request,
    resume_text: Annotated[str | None, Form()] = None,
    job_description: Annotated[str | None, Form()] = None,
    resume_file: Annotated[UploadFile | None, File()] = None,
    jd_file: Annotated[UploadFile | None, File()] = None,
) -> AnalyzeResponse:
    content_type = request.headers.get("content-type", "")

    if "application/json" in content_type:
        payload = await request.json()
        resume_text = payload.get("resume_text", "")
        job_description = payload.get("job_description", "")

    uploaded_resume = await read_upload_text(resume_file)
    uploaded_jd = await read_upload_text(jd_file)
    final_resume = "\n".join(part for part in [resume_text or "", uploaded_resume] if part).strip()
    final_jd = "\n".join(part for part in [job_description or "", uploaded_jd] if part).strip()

    if not final_resume:
        raise HTTPException(status_code=422, detail="Please provide a resume by pasting text or uploading a PDF/DOCX.")
    if not final_jd:
        raise HTTPException(status_code=422, detail="Please provide a job description by pasting text or uploading a PDF/DOCX.")

    analysis = analyze_match(final_resume, final_jd, gemini)
    resume_profile = parse_resume(final_resume, analysis["resume_skills"])
    job_profile = parse_job_description(final_jd, analysis["job_skills"])
    resume_profile["ai_extraction"] = analysis["resume_extracted_profile"]
    job_profile["ai_extraction"] = analysis["job_extracted_profile"]

    return AnalyzeResponse(
        score=analysis["score"],
        matched_skills=analysis["matched_skills"],
        missing_skills=analysis["missing_skills"],
        additional_skills=analysis["additional_skills"],
        semantic_similarity=analysis["semantic_similarity"],
        experience_match=analysis["experience_match"],
        education_match=analysis["education_match"],
        summary=analysis["summary"],
        suggestions=analysis["suggestions"],
        resume_profile=resume_profile,
        job_profile=job_profile,
    )
