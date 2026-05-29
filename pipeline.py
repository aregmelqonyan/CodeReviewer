"""
Sequential pipeline orchestrator.
Runs: BugAgent → SecurityAgent → StyleAgent → CriticAgent
Each agent's output becomes input to the next.
"""

import os
import sys
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

from agents import BugAgent, SecurityAgent, StyleAgent, CriticAgent
from models import ReviewResult
from tools import execute_read_file


def _is_likely_code(text: str) -> bool:
    """Heuristic: check if the input looks like source code."""
    if len(text.strip()) < 10:
        return False
    code_signals = [
        "def ", "class ", "import ", "function ", "var ", "let ", "const ",
        "public ", "private ", "void ", "int ", "return ", "if (", "for (",
        "#include", "<?php", "package ", "{", "}", "()", "->", "=>",
    ]
    return any(sig in text for sig in code_signals)


def run(
    code: Optional[str] = None,
    code_source: str = "paste",
    file_path: Optional[str] = None,
    verbose: bool = True,
) -> ReviewResult:
    """
    Execute the full review pipeline.

    Parameters
    ----------
    code       : source code string (required when code_source='paste')
    code_source: 'paste' or a file path string
    file_path  : local path to read from (triggers file tool call)
    verbose    : print progress to stdout
    """
    pipeline_tool_calls = []

    # ── File reading (pipeline-level tool call) ─────────────────────────────
    if file_path and not code:
        if verbose:
            print(f"\n[Tool] read_code_file → {file_path}")
        tool_result = execute_read_file(file_path)
        pipeline_tool_calls.append(
            {
                "tool": "read_code_file",
                "input": {"file_path": file_path},
                "output": tool_result,
            }
        )
        if not tool_result["success"]:
            raise FileNotFoundError(tool_result["error"])
        code = tool_result["content"]
        code_source = file_path

    if not code:
        raise ValueError("No code provided. Pass code= or file_path=.")

    # ── Input validation ─────────────────────────────────────────────────────
    if not _is_likely_code(code):
        # Still run the pipeline; agents will flag this in their findings
        if verbose:
            print(
                "\n[Warning] The input does not clearly look like source code. "
                "Agents will attempt analysis anyway.\n"
            )

    # ── Agent 1: Bug Detection ───────────────────────────────────────────────
    if verbose:
        print("\n" + "═" * 60)
        print("  AGENT 1 / 4 — Bug Detection Agent  🔍")
        print("═" * 60)

    bug_agent = BugAgent()
    bug_output = bug_agent.analyze(
        code=code,
        code_source=code_source,
        file_path=file_path if file_path else None,
    )

    if verbose:
        _print_agent_summary("Bug Detection", bug_output.findings, bug_output.summary)

    # ── Agent 2: Security Analysis ───────────────────────────────────────────
    if verbose:
        print("\n" + "═" * 60)
        print("  AGENT 2 / 4 — Security Analysis Agent  🔒")
        print("═" * 60)

    security_agent = SecurityAgent()
    security_output = security_agent.analyze(code=code, bug_output=bug_output)

    if verbose:
        _print_agent_summary(
            "Security Analysis", security_output.findings, security_output.summary
        )

    # ── Agent 3: Style & Quality ─────────────────────────────────────────────
    if verbose:
        print("\n" + "═" * 60)
        print("  AGENT 3 / 4 — Style & Quality Agent  ✏️")
        print("═" * 60)

    style_agent = StyleAgent()
    style_output = style_agent.analyze(
        code=code, bug_output=bug_output, security_output=security_output
    )

    if verbose:
        _print_agent_summary(
            "Style & Quality", style_output.findings, style_output.summary
        )

    # ── Agent 4: Critic ──────────────────────────────────────────────────────
    if verbose:
        print("\n" + "═" * 60)
        print("  AGENT 4 / 4 — Critic / Checker Agent  ⚖️")
        print("═" * 60)

    critic_agent = CriticAgent()
    critic_output = critic_agent.evaluate(
        code=code,
        bug_output=bug_output,
        security_output=security_output,
        style_output=style_output,
    )

    if verbose:
        print(f"\n  Faithfulness : {_dim_score(critic_output, 'Faithfulness')}/5")
        print(f"  Completeness : {_dim_score(critic_output, 'Completeness')}/5")
        print(f"  Overall score: {critic_output.overall_score}/5")

    return ReviewResult(
        code=code,
        code_source=code_source,
        bug_output=bug_output,
        security_output=security_output,
        style_output=style_output,
        critic_output=critic_output,
        pipeline_tool_calls=pipeline_tool_calls,
    )


# ── Helpers ──────────────────────────────────────────────────────────────────

def _print_agent_summary(name: str, findings, summary: str) -> None:
    counts = {}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    count_str = ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) or "none"
    print(f"\n  Findings : {len(findings)} total ({count_str})")
    print(f"  Summary  : {summary[:200]}")


def _dim_score(critic_output, dim_name: str) -> str:
    for d in critic_output.dimensions:
        if d.name == dim_name:
            return str(d.score)
    return "?"
