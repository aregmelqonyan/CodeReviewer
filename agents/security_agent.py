"""
Security Analysis Agent — finds vulnerabilities, injection flaws, and insecure patterns.
Receives the code plus the bug agent's findings to avoid duplication.
"""

from typing import Dict, List
from models import AgentOutput, Finding
from agents.base_agent import BaseAgent

OUTPUT_TOOL: Dict = {
    "type": "function",
    "function": {
        "name": "report_security_findings",
        "description": "Report all security vulnerabilities discovered in the code.",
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
                                "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"],
                            },
                            "vulnerability_type": {"type": "string"},
                            "location": {"type": "string"},
                            "description": {"type": "string"},
                            "suggestion": {"type": "string"},
                        },
                        "required": [
                            "severity",
                            "vulnerability_type",
                            "location",
                            "description",
                            "suggestion",
                        ],
                    },
                },
                "summary": {"type": "string"},
                "risk_level": {
                    "type": "string",
                    "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW", "SAFE"],
                },
            },
            "required": ["findings", "summary", "risk_level"],
        },
    },
}


class SecurityAgent(BaseAgent):
    def __init__(self):
        super().__init__("SecurityAnalysisAgent", "security_agent.txt")

    def analyze(self, code: str, bug_output: "AgentOutput") -> AgentOutput:
        """
        Analyze code for security vulnerabilities.
        bug_output is passed so this agent can avoid duplicating bug findings.
        """
        bug_summary = (
            f"Bug Agent found {len(bug_output.findings)} issue(s):\n"
            + "\n".join(
                f"- [{f.severity}] {f.location}: {f.description}"
                for f in bug_output.findings
            )
        ) if bug_output.findings else "Bug Agent found no issues."

        user_message = (
            f"Analyze the following code for security vulnerabilities.\n\n"
            f"CODE:\n```\n{code}\n```\n\n"
            f"CONTEXT — already identified by the Bug Detection Agent (do not duplicate these):\n"
            f"{bug_summary}\n\n"
            "Report every security vulnerability using the report_security_findings tool."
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
                extra={"vulnerability_type": f.get("vulnerability_type", "")},
            )
            for f in result.get("findings", [])
        ]

        return AgentOutput(
            agent_name=self.name,
            findings=findings,
            summary=result.get("summary", "")
            + f" | Overall risk: {result.get('risk_level', 'UNKNOWN')}",
            system_prompt=self.system_prompt,
            user_message=user_message,
            tool_calls=tool_calls,
        )
