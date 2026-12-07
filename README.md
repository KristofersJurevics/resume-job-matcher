# resume-job-matcher

Score a resume (PDF or text) against a job description to see matched keywords, missing keywords, and improvement tips — via CLI or FastAPI web UI.

## Features

- Extracts text from `.pdf` (`pypdf`) or `.txt`/`.md` resumes.
- Computes a 0–100 match score combining phrase/keyword coverage and cosine similarity.
- Lists matched keywords, missing job-description keywords, and actionable suggestions (quantified metrics, sections, length).
- Runs both as a CLI (`resume-job-matcher --resume ... --jd ...`) and a FastAPI web UI (`--serve`).

![resume-job-matcher demo](docs/demo.svg)

## Install

```bash
cd projects/resume-job-matcher
python -m venv .venv
# On Windows: .venv\Scripts\activate
# On macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

Run on the included sample files:

```bash
resume-job-matcher --resume examples/sample_resume.txt --jd examples/sample_jd.txt
```

Sample output:

```text
Match Score: 54.8%
Matched Keywords (7): python, fastapi, sql, postgresql, git, rest api, unit testing
Missing Keywords (4): docker, kubernetes, ci/cd, aws

Suggestions:
  - Add concrete experience for missing JD keywords if applicable: docker, kubernetes, ci/cd, aws.
```

To save a printable Markdown report, redirect the Markdown output to a file:

```bash
resume-job-matcher --resume examples/sample_resume.txt --jd examples/sample_jd.txt --format markdown > match-report.md
```

The report includes the score, matched and missing keywords, and suggestions. Plain text remains the default; `--format json` is also available.

Launch the web UI:

```bash
resume-job-matcher --serve --port 8001
```

## Running tests

```bash
pytest -q
```

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for setup and commit guidelines.

### Good first issues

1. Add DOCX resume support using `python-docx`.
2. Add synonym normalization (e.g., `k8s` ↔ `kubernetes`, `js` ↔ `javascript`).
3. Add a printable/Markdown report export (`--format markdown`).

## Roadmap

- [ ] Custom domain keyword dictionary YAML support
- [ ] Batch score multiple resumes against one JD
- [ ] Optional semantic similarity scoring via embeddings
