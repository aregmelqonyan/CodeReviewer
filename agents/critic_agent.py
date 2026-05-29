"""
Critic / Checker Agent — evaluates the quality of the review itself.
Scores on two dimensions: Faithfulness and Completeness (each 1-5).
Detects weak or unsupported claims from the other agents.
"""

from typing import Dict, List
from models import AgentOutput, CriticDimension, CriticOutput
from agents.base_agent import BaseAgent

OUTPUT_TOOL: Dict = {
    "type": "function",
    "function": {
        "name": "report_critic_assessment",
        "description": (
            "Report the quality assessment of the code review, "
            "scoring on Faithfulness and Completeness."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "dimensions": {
                    "type": "array",
                    "minItems": 2,
                    "maxItems": 2,
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "enum": ["Faithfulness", "Completeness"],
                            },
                            "score": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 5,
                            },
                            "justification": {"type": "string"},
                        },
                        "required": ["name", "score", "justification"],
                    },
                },
                "weak_claims": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Specific findings that appear unsupported or fabricated.",
                },
                "verdict": {
                    "type": "string",
                    "description": "2-3 sentence overall evaluation of the review quality.",
                },
                "final_recommendation": {
                    "type": "string",
                    "description": "What should the developer do based on this review?",
                },
            },
            "required": ["dimensions", "weak_claims", "verdict", "final_recommendation"],
        },
    },
}


def _format_findings(agent_output: AgentOutput) -> str:
    if not agent_output.findings:
        return f"\n### {agent_output.agent_name}: No findings.\nSummary: {agent_output.summary}"
    lines = [f"\n### {agent_output.agent_name} ({len(agent_output.findings)} findings)"]
    lines.append(f"Summary: {agent_output.summary}")
    for f in agent_output.findings:
        extra = f.extra.get("vulnerability_type") or f.extra.get("category") or ""
        tag = f" [{extra}]" if extra else ""
        lines.append(f"  [{f.severity}]{tag} @ {f.location}")
        lines.append(f"    Issue: {f.description}")
        lines.append(f"    Fix: {f.suggestion}")
    return "\n".join(lines)


class CriticAgent(BaseAgent):
    def __init__(self):
        super().__init__("CriticAgent", "critic_agent.txt")

    def evaluate(
        self,
        code: str,
        bug_output: AgentOutput,
        security_output: AgentOutput,
        style_output: AgentOutput,
    ) -> CriticOutput:
        """
        Evaluate the quality of the three agent reviews.
        Scores Faithfulness and Completeness each on a 1-5 scale.
        """
        all_findings = (
            _format_findings(bug_output)
            + _format_findings(security_output)
            + _format_findings(style_output)
        )

        user_message = (
            "You are evaluating the quality of a code review.\n\n"
            f"ORIGINAL CODE:\n```\n{code}\n```\n\n"
            f"REVIEW FINDINGS FROM THREE AGENTS:\n{all_findings}\n\n"
            "Assess this review on Faithfulness (1-5) and Completeness (1-5), "
            "identify weak claims, give a verdict, and provide a final recommendation. "
            "Use the report_critic_assessment tool."
        )

        result, tool_calls = self._call_forced(
            user_message=user_message,
            output_tool=OUTPUT_TOOL,
        )

        dimensions = [
            CriticDimension(
                name=d.get("name", ""),
                score=d.get("score", 1),
                justification=d.get("justification", ""),
            )
            for d in result.get("dimensions", [])
        ]

        return CriticOutput(
            dimensions=dimensions,
            weak_claims=result.get("weak_claims", []),
            verdict=result.get("verdict", ""),
            final_recommendation=result.get("final_recommendation", ""),
            system_prompt=self.system_prompt,
            user_message=user_message,
        )
