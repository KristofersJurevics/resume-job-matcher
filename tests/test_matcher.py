"""Tests for resume-job-matcher."""

import io
import json
from pathlib import Path
from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from resume_job_matcher.cli import main
from resume_job_matcher.matcher import extract_resume_text, match_resume_to_jd
from resume_job_matcher.web import create_app


def _make_pdf_bytes(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 760
    for line in lines:
        c.drawString(50, y, line)
        y -= 20
    c.save()
    return buf.getvalue()


def test_strong_vs_weak_match_scoring_and_keywords():
    jd = "Looking for Python FastAPI developer with SQL, Docker, and AWS experience."
    strong = (
        "Experience: Built Python FastAPI services with SQL, Docker, and AWS, reducing latency by 30%."
    )
    weak = "Graphic designer skilled in Photoshop and print layout."

    strong_res = match_resume_to_jd(strong, jd)
    weak_res = match_resume_to_jd(weak, jd)

    assert strong_res.score > weak_res.score
    assert "python" in strong_res.matched_keywords
    assert "docker" in weak_res.missing_keywords
    assert any("missing JD keywords" in s for s in weak_res.suggestions)


def test_pdf_extraction_via_reportlab():
    pdf_bytes = _make_pdf_bytes([
        "Experience: Python and SQL developer",
        "Built REST API backends and reduced errors by 50%",
    ])
    text = extract_resume_text(pdf_bytes, filename="resume.pdf")
    assert "Python" in text
    res = match_resume_to_jd(text, "Need Python, SQL, and Docker engineer.")
    assert "python" in res.matched_keywords
    assert "docker" in res.missing_keywords


def test_cli_json_output_on_examples(capsys):
    ex = Path(__file__).resolve().parent.parent / "examples"
    code = main(["--resume", str(ex / "sample_resume.txt"), "--jd", str(ex / "sample_jd.txt"), "--format", "json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert 0 < payload["score"] <= 100
    assert "python" in payload["matched_keywords"]
    assert "docker" in payload["missing_keywords"]


def test_fastapi_endpoint_text_and_pdf_upload():
    client = TestClient(create_app())

    r1 = client.post(
        "/api/match",
        data={"resume_text": "Python FastAPI engineer with 10k users.", "jd_text": "Python FastAPI Docker engineer"},
    )
    assert r1.status_code == 200
    assert "python" in r1.json()["matched_keywords"]
    assert "docker" in r1.json()["missing_keywords"]

    pdf_bytes = _make_pdf_bytes(["Skills: Python, Docker, Kubernetes"])
    r2 = client.post(
        "/api/match",
        data={"jd_text": "Need Python and Docker"},
        files={"resume_file": ("cv.pdf", pdf_bytes, "application/pdf")},
    )
    assert r2.status_code == 200
    assert "docker" in r2.json()["matched_keywords"]

    r_bad = client.post("/api/match", data={"resume_text": "", "jd_text": "Python"})
    assert r_bad.status_code == 400


def test_cli_markdown_report_on_examples(capsys):
    ex = Path(__file__).resolve().parent.parent / "examples"
    args = ["--resume", str(ex / "sample_resume.txt"), "--jd", str(ex / "sample_jd.txt")]
    result = match_resume_to_jd(extract_resume_text(ex / "sample_resume.txt"), (ex / "sample_jd.txt").read_text())
    assert main([*args, "--format", "markdown"]) == 0
    report = capsys.readouterr().out
    assert report.startswith("# Resume match report\n")
    assert f"**Match score:** {result.score}%" in report
    assert f"## Matched keywords ({len(result.matched_keywords)})" in report
    assert f"## Missing keywords ({len(result.missing_keywords)})" in report
    assert "- python\n" in report and "- docker\n" in report
    for suggestion in result.suggestions:
        assert f"- {suggestion}" in report
    assert "## Suggestions" in report
    assert str(ex) not in report
    # Selecting Markdown does not change subsequent default text output.
    assert main(args) == 0
    default = capsys.readouterr().out
    assert default.startswith("Match Score:") and not default.startswith("#")
    assert main([*args, "--format", "text"]) == 0
    assert capsys.readouterr().out == default


def test_cli_markdown_report_empty_keywords(tmp_path: Path, capsys):
    resume = tmp_path / "resume.txt"
    jd = tmp_path / "jd.txt"
    resume.write_text("Experience: Python developer")
    jd.write_text("the and for")
    assert main(["--resume", str(resume), "--jd", str(jd), "--format", "markdown"]) == 0
    report = capsys.readouterr().out
    assert "**Match score:** 0.0%" in report
    assert "## Matched keywords (0)\n\nNone" in report
    assert "## Missing keywords (0)\n\nNone" in report


def test_cli_markdown_report_keeps_input_errors(tmp_path: Path, capsys):
    assert main(["--resume", str(tmp_path / "absent.txt"), "--jd", str(tmp_path / "jd.txt"), "--format", "markdown"]) == 2
    captured = capsys.readouterr()
    assert "Error:" in captured.err and captured.out == ""
