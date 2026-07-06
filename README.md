# Resume-JD Matching Tool

An AI-powered Resume-Job Description Matching Tool built with FastAPI, Gemini API, React, Vite, and TailwindCSS. Users can paste or upload resumes and job descriptions, run an analysis, and receive a score with matched skills, missing skills, additional skills, explanation, and improvement suggestions.

## Features

- Paste resume and job description text
- Upload PDF or DOCX files
- Extract resume profile details including name, email, phone, skills, experience, education, certifications, and projects
- Extract job requirements including skills, experience, education, technologies, keywords, and responsibilities
- Gemini-powered skill extraction, semantic similarity, and explanation generation
- Automatic fallbacks using keyword extraction, rapidfuzz, scikit-learn, and sentence-transformers
- Weighted match scoring:
  - 40% skill overlap
  - 30% semantic similarity
  - 20% experience match
  - 10% education match
- Responsive React UI with score circle, progress bar, skill chips, loading state, and error handling

## Folder Structure

```text
resume-jd-matcher/
  backend/
    app.py
    models.py
    services/
    utils/
  frontend/
    src/
      components/
      lib/
    package.json
  samples/
    sample_resume.txt
    sample_job_description.txt
  .env
  .env.example
  README.md
  requirements.txt
  package.json
```

## Installation

Install backend dependencies from the project root:

```bash
pip install -r requirements.txt
```

Install frontend dependencies:

```bash
cd frontend
npm install
```

## Environment Variables

Create `.env` in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash
BACKEND_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
USE_SENTENCE_TRANSFORMERS=1
```

The included `.env.example` shows the required variable names.

## Running Instructions

Start the backend from the `backend` directory:

```bash
cd backend
uvicorn app:app --reload
```

Start the frontend from the `frontend` directory:

```bash
npm run dev
```

Open the Vite URL shown in the terminal, usually:

```text
http://localhost:5173
```

## API Documentation

FastAPI documentation is available while the backend is running:

```text
http://127.0.0.1:8000/docs
```

### POST `/analyze`

Supports JSON requests:

```json
{
  "resume_text": "Resume content...",
  "job_description": "Job description content..."
}
```

Also supports multipart form uploads:

- `resume_text`
- `job_description`
- `resume_file` as PDF or DOCX
- `jd_file` as PDF or DOCX

Example response:

```json
{
  "score": 84,
  "matched_skills": ["Python", "FastAPI", "SQL"],
  "missing_skills": ["Kubernetes"],
  "additional_skills": ["React"],
  "semantic_similarity": 0.82,
  "experience_match": 88,
  "education_match": 90,
  "summary": "Overall Match Score: 84%...",
  "suggestions": ["Learn or highlight Kubernetes"]
}
```

## Sample Files

Use these files to test realistic AI output:

- `samples/sample_resume.txt`
- `samples/sample_job_description.txt`

## Sample Screenshots Placeholder

Add screenshots here after running the application locally:

- Home and upload screen
- Analysis loading state
- Results screen with score and skill chips

## Future Improvements

- Add authentication for saved analyses
- Export reports as PDF
- Store analysis history in a database
- Add configurable scoring weights
- Add recruiter-facing comparison across multiple resumes
