"""
Style & Quality Agent — checks naming, complexity, documentation, and code smells.
Receives all prior findings so it focuses only on style issues.
"""

from typing import Dict, List
from models import AgentOutput, Finding
from agents.base_agent import BaseAgent

OUTPUT_TOOL: Dict = {
    "type": "function",
    "function": {
        "name": "report_style_findings",
        "description": "Report all style, quality, and maintainability issues in the code.",
        "parameters": {
            "type": "object",
            "properties": {
                "findings": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "severity": {
                                "type": "string",
                                "enum": ["HIGH", "MEDIUM", "LOW", "INFO"],
                            },
                            "category": {
                                "type": "string",
                                "enum": [
                                    "naming",
                                    "complexity",
                                    "duplication",
                                    "documentation",
                                    "dead_code",
                                    "error_handling",
                                    "type_hints",
                                    "configuration",
                                    "other",
                                ],
                            },
                            "location": {"type": "string"},
                            "description": {"type": "string"},
                            "suggestion": {"type": "string"},
                        },
                        "required": [
                            "severity",
                            "category",
                            "location",
                            "description",
                            "suggestion",
                        ],
                    },
                },
                "summary": {"type": "string"},
                "code_quality_grade": {
                    "type": "string",
                    "enum": ["A", "B", "C", "D", "F"],
                },
            },
            "required": ["findings", "summary", "code_quality_grade"],
        },
    },
}


class StyleAgent(BaseAgent):
    def __init__(self):
        super().__init__("StyleQualityAgent", "style_agent.txt")

    def analyze(
        self, code: str, bug_output: "AgentOutput", security_output: "AgentOutput"
    ) -> AgentOutput:
        """
        Analyze code for style and quality issues.
        Prior findings are provided to avoid duplicating what bug/security agents found.
        """
        prior_issues = []
        for f in bug_output.findings:
            prior_issues.append(f"[BUG/{f.severity}] {f.location}: {f.description}")
        for f in security_output.findings:
            prior_issues.append(f"[SECURITY/{f.severity}] {f.location}: {f.description}")

        prior_context = (
            "Prior agents identified:\n" + "\n".join(f"- {i}" for i in prior_issues)
            if prior_issues
            else "No prior findings from bug or security agents."
        )

        user_message = (
            f"Analyze the following code for style, quality, and maintainability issues.\n\n"
            f"CODE:\n```\n{code}\n```\n\n"
            f"CONTEXT — already reported (do not duplicate):\n{prior_context}\n\n"
            "Report every style and quality issue using the report_style_findings tool."
        )

        result, tool_calls = self._call_forced(
            user_message=user_message,
            output_tool=OUTPUT_TOOL,
        )

        findings = [
            Finding(
                severity=f.get("severity", "INFO"),
                location=f.get("location", "unknown"),
                description=f.get("description", ""),
                suggestion=f.get("suggestion", ""),
                extra={"category": f.get("category", "other")},
            )
            for f in result.get("findings", [])
        ]

        return AgentOutput(
            agent_name=self.name,
            findings=findings,
            summary=result.get("summary", "")
            + f" | Grade: {result.get('code_quality_grade', '?')}",
            system_prompt=self.system_prompt,
            user_message=user_message,
            tool_calls=tool_calls,
        )
