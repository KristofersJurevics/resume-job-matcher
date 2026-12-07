"""CLI entry point for resume-job-matcher."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
import uvicorn

from .matcher import extract_resume_text, match_resume_to_jd
from .reports import render_markdown
from .web import create_app


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="resume-job-matcher",
        description="Score a resume (PDF/TXT) against a job description via CLI or Web UI.",
    )
    parser.add_argument("--serve", action="store_true", help="Launch FastAPI web UI.")
    parser.add_argument("--port", type=int, default=8001, help="Web server port (default: 8001).")
    parser.add_argument("--resume", "-r", help="Path to resume (.pdf, .txt, .md).")
    parser.add_argument("--jd", "-j", help="Path to job description text file.")
    parser.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.serve:
        uvicorn.run(create_app(), host="127.0.0.1", port=args.port)
        return 0

    if not args.resume or not args.jd:
        parser.error("Provide --serve OR both --resume and --jd.")

    try:
        resume_text = extract_resume_text(Path(args.resume))
        jd_path = Path(args.jd)
        if not jd_path.is_file():
            raise FileNotFoundError(f"Job description file not found: {jd_path}")
        jd_text = jd_path.read_text(encoding="utf-8")
        result = match_resume_to_jd(resume_text, jd_text)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(asdict(result), indent=2))
    elif args.format == "markdown":
        print(render_markdown(result))
    else:
        print(f"Match Score: {result.score}%")
        print(f"Matched Keywords ({len(result.matched_keywords)}): {', '.join(result.matched_keywords) or 'None'}")
        print(f"Missing Keywords ({len(result.missing_keywords)}): {', '.join(result.missing_keywords) or 'None'}")
        print("\nSuggestions:")
        for s in result.suggestions:
            print(f"  - {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
