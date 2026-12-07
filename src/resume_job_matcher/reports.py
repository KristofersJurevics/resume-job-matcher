"""Printable report rendering for resume-job-matcher."""

from .matcher import MatchResult


def render_markdown(result: MatchResult) -> str:
    lines = ["# Resume match report", "", f"**Match score:** {result.score}%"]
    for title, values in (
        (f"Matched keywords ({len(result.matched_keywords)})", result.matched_keywords),
        (f"Missing keywords ({len(result.missing_keywords)})", result.missing_keywords),
        ("Suggestions", result.suggestions),
    ):
        lines.extend(["", f"## {title}", ""])
        lines.extend([f"- {value}" for value in values] or ["None"])
    return "\n".join(lines)
