"""
Saves a structured trace of every run to runs/<timestamp>.json.
Required by the assignment: user input, every agent prompt+response,
tool calls, and the final answer must be persisted.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

RUNS_DIR = Path(__file__).parent / "runs"


def _finding_to_dict(f) -> Dict:
    return {
        "severity": f.severity,
        "location": f.location,
        "description": f.description,
        "suggestion": f.suggestion,
        **f.extra,
    }


def _agent_output_to_dict(ao) -> Dict:
    return {
        "agent_name": ao.agent_name,
        "system_prompt": ao.system_prompt,
        "user_message": ao.user_message,
        "tool_calls": ao.tool_calls,
        "findings": [_finding_to_dict(f) for f in ao.findings],
        "summary": ao.summary,
    }


def _critic_output_to_dict(co) -> Dict:
    return {
        "agent_name": "CriticAgent",
        "system_prompt": co.system_prompt,
        "user_message": co.user_message,
        "dimensions": [
            {"name": d.name, "score": d.score, "justification": d.justification}
            for d in co.dimensions
        ],
        "overall_score": co.overall_score,
        "weak_claims": co.weak_claims,
        "verdict": co.verdict,
        "final_recommendation": co.final_recommendation,
    }


def save_run(result, error: str = None) -> Path:
    """Serialize ReviewResult (or an error state) to runs/<timestamp>.json."""
    RUNS_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = RUNS_DIR / f"{timestamp}.json"

    if error:
        payload: Dict[str, Any] = {
            "timestamp": datetime.now().isoformat(),
            "status": "error",
            "error": error,
        }
    else:
        payload = {
            "timestamp": datetime.now().isoformat(),
            "status": "success",
            "user_input": {
                "source": result.code_source,
                "code_length_chars": len(result.code),
                "code_preview": result.code[:300] + ("..." if len(result.code) > 300 else ""),
            },
            "pipeline_tool_calls": result.pipeline_tool_calls,
            "agents": [
                _agent_output_to_dict(result.bug_output),
                _agent_output_to_dict(result.security_output),
                _agent_output_to_dict(result.style_output),
                _critic_output_to_dict(result.critic_output),
            ],
            "final_answer": {
                "total_findings": result.total_findings,
                "bug_count": len(result.bug_output.findings),
                "security_count": len(result.security_output.findings),
                "style_count": len(result.style_output.findings),
                "critic_dimensions": [
                    {"name": d.name, "score": d.score}
                    for d in result.critic_output.dimensions
                ],
                "overall_score": result.critic_output.overall_score,
                "verdict": result.critic_output.verdict,
                "final_recommendation": result.critic_output.final_recommendation,
            },
        }

    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    return out_path
