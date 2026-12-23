"""Document text extraction (PDF via PyMuPDF, DOCX via python-docx/XML) and NLP resume parsing."""
from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile
from typing import Any, Dict, List

from app.ai.skills_taxonomy import (
    ACTION_VERBS,
    WEAK_PHRASES,
    extract_soft_skills,
    extract_technical_skills,
)

try:
    import pymupdf as fitz  # type: ignore  # PyMuPDF

    HAS_PYMUPDF = True
except ImportError:  # pragma: no cover
    try:
        import fitz  # type: ignore

        HAS_PYMUPDF = True
    except ImportError:
        fitz = None
        HAS_PYMUPDF = False

try:
    import docx as python_docx  # type: ignore

    HAS_PYTHON_DOCX = True
except ImportError:  # pragma: no cover
    python_docx = None
    HAS_PYTHON_DOCX = False

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}")
URL_RE = re.compile(r"https?://[^\s,;|)]+|(?:github|linkedin)\.com/[^\s,;|)]+", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")
METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?%|\$\d+[kKmMbB]?|\b\d+\+?\s*(?:users|clients|requests|ms|x|projects|pipelines|engineers|students|customers|downloads|stars|hrs|hours)\b", re.IGNORECASE)

SECTION_HEADERS = {
    "summary": ["summary", "objective", "professional summary", "profile", "about me", "career objective"],
    "education": ["education", "academic background", "academics", "qualifications"],
    "experience": ["experience", "work experience", "employment", "professional experience", "work history"],
    "internships": ["internship", "internships", "training", "industrial training"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack", "tools"],
    "projects": ["projects", "personal projects", "academic projects", "key projects", "portfolio"],
    "certifications": ["certifications", "certificates", "licenses", "courses", "credentials"],
    "achievements": ["achievements", "awards", "honors", "accomplishments", "publications", "hackathons"],
}

DEGREE_PATTERNS = [
    r"\b(?:ph\.?d|doctorate)\b",
    r"\b(?:m\.?s\.?|m\.?sc\.?|m\.?tech|master(?:'s)?|mba|m\.?eng)\b",
    r"\b(?:b\.?s\.?|b\.?sc\.?|b\.?tech|b\.?e\.?|bachelor(?:'s)?|b\.?eng|bca)\b",
    r"\b(?:associate(?:'s)?|diploma)\b",
]

JOB_TITLE_TERMS = [
    "software engineer", "full stack developer", "full-stack developer", "frontend developer",
    "backend developer", "python developer", "data scientist", "machine learning engineer",
    "ml engineer", "data analyst", "devops engineer", "cloud engineer", "product manager",
    "qa engineer", "security analyst", "mobile developer", "ui/ux designer", "web developer",
    "intern", "software engineering intern", "research assistant", "teaching assistant",
    "tech lead", "engineering manager", "solutions architect", "sde", "swe",
]


def extract_text_from_bytes(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Extract plain text and basic layout metadata from PDF, DOCX, or TXT files."""
    lower_name = filename.lower()
    if lower_name.endswith(".pdf"):
        if HAS_PYMUPDF:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            try:
                pages = [page.get_text("text") for page in doc]
                text = "\n".join(pages).strip()
                return {"text": text, "page_count": len(doc), "parser": "pymupdf"}
            finally:
                doc.close()
        raise RuntimeError(
            "PDF extraction requires PyMuPDF (install `pip install PyMuPDF` from requirements.txt)."
        )

    if lower_name.endswith(".docx"):
        if HAS_PYTHON_DOCX:
            document = python_docx.Document(io.BytesIO(file_bytes))
            paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
            for table in document.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        paragraphs.append(row_text)
            return {"text": "\n".join(paragraphs).strip(), "page_count": max(1, len(paragraphs) // 35), "parser": "python-docx"}
        # Pure stdlib DOCX XML extraction fallback (DOCX is a ZIP with word/document.xml)
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as archive:
            xml_bytes = archive.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        lines: List[str] = []
        for para in root.findall(".//w:p", ns):
            texts = [node.text for node in para.findall(".//w:t", ns) if node.text]
            line = "".join(texts).strip()
            if line:
                lines.append(line)
        return {"text": "\n".join(lines).strip(), "page_count": max(1, len(lines) // 35), "parser": "docx-xml"}

    if lower_name.endswith(".txt"):
        text = file_bytes.decode("utf-8", errors="ignore").strip()
        return {"text": text, "page_count": max(1, len(text.splitlines()) // 45), "parser": "plain-text"}

    raise ValueError("Unsupported file format. Upload a PDF, DOCX, or TXT file.")


def _segment_sections(text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {"header": []}
    current_section = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        cleaned_header = re.sub(r"[:\-_|#*]+$", "", line).strip().lower()
        matched_section = None
        if len(cleaned_header.split()) <= 4:
            for sec_name, aliases in SECTION_HEADERS.items():
                if cleaned_header in aliases:
                    matched_section = sec_name
                    break
        if matched_section:
            current_section = matched_section
            sections.setdefault(current_section, [])
        else:
            sections.setdefault(current_section, []).append(line)
    return sections


def _extract_name(header_lines: List[str], email: str | None) -> str | None:
    for line in header_lines[:4]:
        if email and email in line:
            continue
        if re.search(r"[@/|]|\d{4}|http|linkedin|github", line, re.IGNORECASE):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(w.replace("-", "").replace(".", "").isalpha() for w in words):
            return line.title() if line.isupper() else line
    return None


def _estimate_experience_years(experience_lines: List[str], full_text: str) -> float:
    explicit = re.findall(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience", full_text, re.IGNORECASE)
    if explicit:
        return round(min(40.0, max(float(x) for x in explicit)), 1)
    years = [int(y) for y in YEAR_RE.findall(" ".join(experience_lines))]
    if len(years) >= 2:
        span = max(years) - min(years)
        if 0 <= span <= 35:
            return float(span)
    return 0.0


def _extract_bullets(lines: List[str]) -> List[str]:
    return [line.lstrip("•*-–· ").strip() for line in lines if len(line.strip()) > 3]


def _extract_keywords(text: str, limit: int = 25) -> List[str]:
    stop = {
        "the", "and", "for", "with", "that", "this", "from", "have", "has", "was", "were",
        "are", "been", "being", "will", "would", "could", "should", "into", "over", "under",
        "using", "used", "about", "more", "than", "also", "such", "their", "your", "our",
        "work", "worked", "team", "role", "skills", "experience", "education", "projects",
        "summary", "present", "years", "year", "months", "month", "strong", "ability",
    }
    tokens = re.findall(r"\b[a-zA-Z][a-zA-Z0-9+#.-]{2,}\b", text.lower())
    freq: Dict[str, int] = {}
    for tok in tokens:
        if tok in stop or tok.isdigit():
            continue
        freq[tok] = freq.get(tok, 0) + 1
    ranked = sorted(freq.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, _ in ranked[:limit]]


def parse_resume_text(text: str, page_count: int = 1) -> Dict[str, Any]:
    """Parse raw resume text into structured sections, entities, skills, and quality signals."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Resume appears to be empty or unreadable.")

    sections = _segment_sections(cleaned)
    header_lines = sections.get("header", [])
    email_match = EMAIL_RE.search(cleaned)
    phone_match = PHONE_RE.search(cleaned)
    email = email_match.group(0) if email_match else None
    phone = phone_match.group(0) if phone_match else None
    urls = list(dict.fromkeys(URL_RE.findall(cleaned)))

    edu_lines = sections.get("education", [])
    exp_lines = sections.get("experience", [])
    intern_lines = sections.get("internships", [])
    proj_lines = sections.get("projects", [])
    cert_lines = sections.get("certifications", [])
    ach_lines = sections.get("achievements", [])
    summary_lines = sections.get("summary", [])

    # Detect degrees
    degrees_found: List[str] = []
    edu_text = "\n".join(edu_lines) if edu_lines else cleaned
    for pat in DEGREE_PATTERNS:
        m = re.search(pat, edu_text, re.IGNORECASE)
        if m:
            degrees_found.append(m.group(0))

    # Detect university lines
    university = None
    for line in edu_lines:
        if re.search(r"university|institute|college|school of|academy|polytechnic", line, re.IGNORECASE):
            university = line
            break

    # Detect job titles
    low_text = cleaned.lower()
    job_titles = [t.title() for t in JOB_TITLE_TERMS if t in low_text]
    if intern_lines and "Intern" not in job_titles:
        job_titles.append("Intern")

    tech_skills = extract_technical_skills(cleaned)
    soft_skills = extract_soft_skills(cleaned)

    # Readability & writing signals
    bullets = _extract_bullets(exp_lines + intern_lines + proj_lines)
    words = re.findall(r"\b\w+\b", cleaned)
    word_count = len(words)
    sentences = [s.strip() for s in re.split(r"[.!?]+", cleaned) if len(s.strip().split()) >= 3]
    avg_sentence_len = round(sum(len(s.split()) for s in sentences) / max(1, len(sentences)), 1)
    quantified_bullets = [b for b in bullets if METRIC_RE.search(b)]
    action_verb_hits = sorted(
        {verb for verb in ACTION_VERBS if re.search(rf"\b{re.escape(verb)}\b", low_text)}
    )
    weak_phrase_hits = [p for p in WEAK_PHRASES if p in low_text]

    present_sections = [
        name for name in ("summary", "education", "experience", "internships", "skills", "projects", "certifications", "achievements")
        if sections.get(name)
    ]

    return {
        "personal_info": {
            "name": _extract_name(header_lines, email),
            "email": email,
            "phone": phone,
            "links": urls[:6],
            "linkedin": next((u for u in urls if "linkedin" in u.lower()), None),
            "github": next((u for u in urls if "github" in u.lower()), None),
        },
        "summary": " ".join(summary_lines)[:800],
        "education": {
            "raw_lines": edu_lines[:15],
            "degrees": list(dict.fromkeys(degrees_found)),
            "university": university,
            "graduation_years": sorted(set(YEAR_RE.findall("\n".join(edu_lines))))[-2:],
        },
        "experience": {
            "raw_lines": exp_lines[:40],
            "bullet_count": len(_extract_bullets(exp_lines)),
            "estimated_years": _estimate_experience_years(exp_lines + intern_lines, cleaned),
        },
        "internships": {
            "raw_lines": intern_lines[:20],
            "detected": bool(intern_lines) or "intern" in low_text,
        },
        "projects": {
            "raw_lines": proj_lines[:30],
            "count_estimate": max(
                len([l for l in proj_lines if l.startswith(("#", "*")) or (len(l.split()) <= 8 and not l.startswith(("-", "•")))]),
                1 if proj_lines else 0,
            ),
        },
        "certifications": cert_lines[:15],
        "achievements": ach_lines[:15],
        "technical_skills": tech_skills,
        "soft_skills": soft_skills,
        "job_titles": list(dict.fromkeys(job_titles))[:8],
        "keywords": _extract_keywords(cleaned, limit=30),
        "sections_present": present_sections,
        "metrics": {
            "word_count": word_count,
            "page_count": page_count,
            "avg_sentence_length": avg_sentence_len,
            "total_bullets": len(bullets),
            "quantified_bullets_count": len(quantified_bullets),
            "action_verbs_found": action_verb_hits,
            "weak_phrases_found": weak_phrase_hits,
            "has_contact_info": bool(email and phone),
        },
    }
