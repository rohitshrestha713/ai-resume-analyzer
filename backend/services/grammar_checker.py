"""
Grammar & Spelling Checker — services/grammar_checker.py

Wraps language_tool_python (offline LanguageTool Java process).

Design decisions:
  • Singleton _tool instance — LanguageTool is expensive to spin up (~1–2 s)
  • Thread-based timeout (15 s) so a hung JVM never blocks a request
  • Graceful degradation — if LT is unavailable, returns empty result
    (grammar checking is non-critical: the rest of the analysis still works)
"""
from __future__ import annotations

import concurrent.futures
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Lazy singleton — created once on first use
_tool: Optional[object] = None


def _get_tool():
    global _tool
    if _tool is None:
        import language_tool_python  # noqa: PLC0415 — lazy import

        _tool = language_tool_python.LanguageTool("en-US")
    return _tool


def shutdown_tool() -> None:
    """Call at application shutdown to cleanly close the LanguageTool JVM."""
    global _tool
    if _tool is not None:
        try:
            _tool.close()
        except Exception:
            pass
        _tool = None


# ── Public entry point ────────────────────────────────────────────


def check_grammar(text: str) -> dict:
    """
    Run grammar and spelling checks on the given text.

    Parameters
    ----------
    text : str  Raw resume text (will be limited to 3 000 chars for speed)

    Returns
    -------
    dict with keys:
        issues      : list[dict]  (message, rule, context, replacements, category)
        issue_count : int
        error       : str | None  (set if grammar check was skipped)
    """
    if not text or len(text.strip()) < 15:
        return {"issues": [], "issue_count": 0}

    limited = text[:3000]

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(_run_check, limited)
        try:
            return future.result(timeout=15)
        except concurrent.futures.TimeoutError:
            logger.warning("Grammar check timed out after 15 s")
            return {
                "issues": [],
                "issue_count": 0,
                "error": "Grammar check timed out — skipped.",
            }
        except Exception as exc:
            logger.warning("Grammar check failed: %s", exc)
            return {
                "issues": [],
                "issue_count": 0,
                "error": f"Grammar check unavailable: {exc}",
            }


def _run_check(text: str) -> dict:
    """Execute the actual LanguageTool check (runs in a thread)."""
    tool = _get_tool()
    matches = tool.check(text)  # type: ignore[attr-defined]

    issues: list[dict] = []
    for match in matches[:60]:  # cap at 60 to avoid overwhelming the UI
        start = max(0, match.offset - 30)
        end = min(len(text), match.offset + match.errorLength + 30)
        context = text[start:end].replace("\n", " ")

        issues.append({
            "message":      match.message,
            "rule":         match.ruleId,
            "context":      context,
            "offset":       match.offset,
            "length":       match.errorLength,
            "replacements": list(match.replacements[:3]),
            "category":     match.category,
        })

    return {"issues": issues, "issue_count": len(issues)}
