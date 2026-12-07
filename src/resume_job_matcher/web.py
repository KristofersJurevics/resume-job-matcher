"""FastAPI web UI and API for resume-job-matcher."""

from dataclasses import asdict
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse

from .matcher import extract_resume_text, match_resume_to_jd

HTML_UI = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Resume-Job Matcher</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 860px; margin: 2rem auto; padding: 0 1rem; background: #f8fafc; color: #0f172a; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1rem; }
  .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.1rem; margin-bottom: 1rem; }
  textarea { width: 100%; height: 180px; padding: 0.6rem; border: 1px solid #cbd5e1; border-radius: 8px; box-sizing: border-box; font: inherit; }
  button { background: #0f766e; color: #fff; border: 0; border-radius: 8px; padding: 0.65rem 1.2rem; font-weight: 700; cursor: pointer; }
  .pill { display: inline-block; padding: 0.2rem 0.55rem; border-radius: 999px; font-size: 0.8rem; margin: 0.2rem; }
  .ok { background: #dcfce7; color: #166534; }
  .miss { background: #fee2e2; color: #991b1b; }
</style>
</head>
<body>
  <h1>Resume &harr; Job Description Matcher</h1>
  <div class="grid">
    <div class="card">
      <h3>Resume (PDF/TXT or paste)</h3>
      <input id="rfile" type="file" accept=".pdf,.txt,.md" style="margin-bottom:0.5rem;" />
      <textarea id="rtext" placeholder="Or paste resume text here..."></textarea>
    </div>
    <div class="card">
      <h3>Job Description</h3>
      <textarea id="jd" placeholder="Paste target job description here..."></textarea>
    </div>
  </div>
  <button onclick="runMatch()">Analyze Match</button>
  <div id="out" class="card" style="margin-top:1rem; display:none;"></div>
<script>
async function runMatch() {
  const fd = new FormData();
  const f = document.getElementById("rfile").files[0];
  if (f) fd.append("resume_file", f);
  fd.append("resume_text", document.getElementById("rtext").value);
  fd.append("jd_text", document.getElementById("jd").value);
  const res = await fetch("/api/match", { method: "POST", body: fd });
  const d = await res.json();
  const out = document.getElementById("out");
  out.style.display = "block";
  if (!res.ok) { out.textContent = d.detail || "Error"; return; }
  out.innerHTML = `
    <h2>Match Score: ${d.score}%</h2>
    <div><strong>Matched:</strong> ${d.matched_keywords.map(k => `<span class="pill ok">${k}</span>`).join("") || "None"}</div>
    <div style="margin-top:0.5rem;"><strong>Missing:</strong> ${d.missing_keywords.map(k => `<span class="pill miss">${k}</span>`).join("") || "None"}</div>
    <h3>Suggestions</h3>
    <ul>${d.suggestions.map(s => `<li>${s}</li>`).join("")}</ul>
  `;
}
</script>
</body>
</html>
"""


def create_app() -> FastAPI:
    app = FastAPI(title="resume-job-matcher")

    @app.get("/", response_class=HTMLResponse)
    def home():
        return HTML_UI

    @app.post("/api/match")
    async def api_match(
        jd_text: str = Form(...),
        resume_text: str = Form(""),
        resume_file: UploadFile | None = File(None),
    ):
        try:
            if resume_file is not None and resume_file.filename:
                raw = await resume_file.read()
                resolved_resume = extract_resume_text(raw, filename=resume_file.filename)
            else:
                resolved_resume = resume_text
            result = match_resume_to_jd(resolved_resume, jd_text)
            return asdict(result)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return app
