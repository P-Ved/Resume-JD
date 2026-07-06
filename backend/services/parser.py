import io
import re
from typing import Any

import pdfplumber
from docx import Document
from fastapi import HTTPException, UploadFile

from services.skills import keyword_extract_skills
from utils.text import clean_lines, extract_email, extract_phone, first_likely_name, normalize_space


MAX_FILE_BYTES = 8 * 1024 * 1024


async def read_upload_text(upload: UploadFile | None) -> str:
    if upload is None:
        return ""
    content = await upload.read()
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail=f"{upload.filename} exceeds the 8 MB upload limit.")
    filename = (upload.filename or "").lower()
    try:
        if filename.endswith(".pdf"):
            return extract_pdf_text(content)
        if filename.endswith(".docx"):
            return extract_docx_text(content)
    except Exception as exc:
        filetype = "PDF" if filename.endswith(".pdf") else "DOCX"
        raise HTTPException(status_code=400, detail=f"Unable to read {filetype} file. Please upload a valid file.") from exc
    raise HTTPException(status_code=400, detail="Unsupported file type. Upload a PDF or DOCX file.")


def extract_pdf_text(content: bytes) -> str:
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    return normalize_space("\n".join(pages))


def extract_docx_text(content: bytes) -> str:
    document = Document(io.BytesIO(content))
    paragraphs = [paragraph.text for paragraph in document.paragraphs]
    table_cells = [cell.text for table in document.tables for row in table.rows for cell in row.cells]
    return normalize_space("\n".join(paragraphs + table_cells))


def parse_resume(text: str, skills: list[str] | None = None) -> dict[str, Any]:
    lines = clean_lines(text)
    return {
        "name": first_likely_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "skills": skills or keyword_extract_skills(text),
        "experience": extract_experience(text),
        "education": extract_section(lines, ["education", "academic"]),
        "certifications": extract_section(lines, ["certification", "certificate"]),
        "projects": extract_section(lines, ["projects", "portfolio"]),
    }


def parse_job_description(text: str, skills: list[str] | None = None) -> dict[str, Any]:
    lines = clean_lines(text)
    return {
        "required_skills": skills or keyword_extract_skills(text),
        "preferred_skills": extract_section(lines, ["preferred", "nice to have", "bonus"]),
        "experience": extract_experience(text),
        "education": extract_section(lines, ["education", "degree", "qualification"]),
        "technologies": skills or keyword_extract_skills(text),
        "keywords": top_keywords(text),
        "responsibilities": extract_section(lines, ["responsibilities", "what you will do", "duties"]),
    }


def extract_experience(text: str) -> dict[str, Any]:
    year_matches = [int(value) for value in re.findall(r"(\d{1,2})\+?\s*(?:years|yrs)\b", text or "", re.I)]
    months_matches = [int(value) / 12 for value in re.findall(r"(\d{1,2})\+?\s*months\b", text or "", re.I)]
    years = max(year_matches + months_matches, default=0)
    return {"years": round(float(years), 1), "text": summarize_experience_line(text)}


def summarize_experience_line(text: str) -> str:
    for line in clean_lines(text):
        if re.search(r"\b(experience|engineer|developer|intern|analyst|manager)\b", line, re.I):
            return line[:240]
    return ""


def extract_section(lines: list[str], headings: list[str], max_items: int = 6) -> list[str]:
    found: list[str] = []
    capture = False
    for line in lines:
        lower = line.lower().rstrip(":")
        if any(heading in lower for heading in headings):
            capture = True
            if len(line.split()) > 2:
                found.append(line)
            continue
        if capture and re.match(r"^[A-Z][A-Za-z &/]{2,}:?$", line) and len(line.split()) <= 4:
            break
        if capture:
            found.append(line)
        if len(found) >= max_items:
            break
    return found[:max_items]


def top_keywords(text: str, limit: int = 18) -> list[str]:
    words = re.findall(r"\b[a-zA-Z][a-zA-Z+#.]{2,}\b", text.lower())
    stop = {"the", "and", "for", "with", "you", "our", "are", "will", "that", "this", "from", "have", "your"}
    counts: dict[str, int] = {}
    for word in words:
        if word not in stop:
            counts[word] = counts.get(word, 0) + 1
    return [word for word, _ in sorted(counts.items(), key=lambda item: item[1], reverse=True)[:limit]]
