"""Resume text extraction, keyword analysis, and JD match scoring."""

from collections import Counter
from dataclasses import dataclass
import io
import math
from pathlib import Path
import re

from pypdf import PdfReader

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#./-]{1,30}")
_STOPWORDS = {
    "and", "the", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "will", "your", "our", "all", "you", "they", "their", "about",
    "into", "over", "more", "than", "such", "able", "must", "should", "can",
    "work", "working", "team", "role", "looking", "years", "year", "experience",
    "strong", "good", "skills", "required", "preferred", "using", "build", "built",
    "join", "company", "position", "candidate", "responsibilities", "requirements",
}
_PHRASES = (
    "machine learning", "deep learning", "data analysis", "rest api", "restful api",
    "unit testing", "integration testing", "ci/cd", "version control", "system design",
    "project management", "cloud computing", "natural language processing", "computer vision",
    "full stack", "backend", "frontend", "micro services", "microservices", "sql",
    "python", "typescript", "javascript", "react", "fastapi", "django", "flask",
    "docker", "kubernetes", "aws", "gcp", "azure", "postgres", "postgresql", "sqlite",
    "git", "linux", "pandas", "numpy", "streamlit", "agile", "scrum", "graphql",
)


@dataclass
class MatchResult:
    score: float
    matched_keywords: list[str]
    missing_keywords: list[str]
    suggestions: list[str]


def extract_resume_text(source: Path | bytes, filename: str = "") -> str:
    """Extract UTF-8 text from .txt/.md or .pdf input."""
    if isinstance(source, Path):
        if not source.is_file():
            raise FileNotFoundError(f"Resume file not found: {source}")
        name = source.name.lower()
        raw = source.read_bytes()
    else:
        name = filename.lower()
        raw = source

    if name.endswith(".pdf") or raw.lstrip().startswith(b"%PDF"):
        reader = PdfReader(io.BytesIO(raw))
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        if not text:
            raise ValueError("PDF resume contains no extractable text.")
        return text

    text = raw.decode("utf-8", errors="replace").strip()
    if not text:
        raise ValueError("Resume text is empty.")
    return text


def _normalize_tokens(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in _WORD_RE.findall(text.lower()):
        clean = raw.strip(".-/")
        if len(clean) >= 2 and clean not in _STOPWORDS:
            tokens.append(clean)
    return tokens


def extract_keywords(text: str, limit: int = 25) -> list[str]:
    """Extract high-signal phrases and technical/domain keywords ordered by importance."""
    low = text.lower()
    found: list[str] = []
    seen: set[str] = set()

    for phrase in _PHRASES:
        if re.search(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", low):
            if phrase not in seen:
                found.append(phrase)
                seen.add(phrase)

    counts = Counter(_normalize_tokens(text))
    for word, _ in counts.most_common(limit * 2):
        if word not in seen and not word.isdigit():
            found.append(word)
            seen.add(word)
        if len(found) >= limit:
            break

    return found[:limit]


def _cosine_similarity(a: list[str], b: list[str]) -> float:
    ca, cb = Counter(a), Counter(b)
    if not ca or not cb:
        return 0.0
    dot = sum(ca[k] * cb.get(k, 0) for k in ca)
    norm_a = math.sqrt(sum(v * v for v in ca.values()))
    norm_b = math.sqrt(sum(v * v for v in cb.values()))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


def match_resume_to_jd(resume_text: str, jd_text: str) -> MatchResult:
    """Compare resume against job description and compute match score + recommendations."""
    if not resume_text.strip():
        raise ValueError("Resume text cannot be empty.")
    if not jd_text.strip():
        raise ValueError("Job description text cannot be empty.")

    jd_keywords = extract_keywords(jd_text, limit=20)
    res_low = resume_text.lower()
    res_tokens = set(_normalize_tokens(resume_text))

    matched: list[str] = []
    missing: list[str] = []
    for kw in jd_keywords:
        if " " in kw or "/" in kw or "+" in kw or "#" in kw:
            hit = kw in res_low
        else:
            hit = kw in res_tokens
        if hit:
            matched.append(kw)
        else:
            missing.append(kw)

    kw_ratio = len(matched) / (len(jd_keywords) or 1)
    cos = _cosine_similarity(_normalize_tokens(resume_text), _normalize_tokens(jd_text))
    score = round(min(100.0, (0.7 * kw_ratio + 0.3 * cos) * 100.0), 1)

    suggestions: list[str] = []
    if missing:
        top_missing = ", ".join(missing[:6])
        suggestions.append(f"Add concrete experience for missing JD keywords if applicable: {top_missing}.")
    if not re.search(r"\b\d+(?:\.\d+)?\s*(%|x|ms|s|k|m|users|requests|hours)\b", res_low):
        suggestions.append("Include quantified impact metrics (e.g., 'reduced latency by 35%' or 'served 10k users').")
    if not any(h in res_low for h in ("experience", "projects", "skills", "education")):
        suggestions.append("Add clear section headings (Experience, Projects, Skills, Education) for ATS readability.")
    word_count = len(resume_text.split())
    if word_count < 120:
        suggestions.append("Resume looks brief (<120 words); expand bullet points with tools used and outcomes.")
    elif word_count > 1200:
        suggestions.append("Resume is long (>1200 words); tighten bullets to keep it focused and scannable.")
    if not suggestions:
        suggestions.append("Strong keyword alignment and quantified structure; tailor your top summary to the role.")

    return MatchResult(
        score=score,
        matched_keywords=matched,
        missing_keywords=missing,
        suggestions=suggestions,
    )
