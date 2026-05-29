"""
Bug Detection Agent — finds logic errors, runtime bugs, and correctness issues.
When the user provides a file path, this agent uses the read_code_file tool
to load the code before analysis.
"""

from typing import Dict, List, Optional
from models import AgentOutput, Finding
from agents.base_agent import BaseAgent
from tools import READ_FILE_TOOL, TOOL_EXECUTORS

OUTPUT_TOOL: Dict = {
    "type": "function",
    "function": {
        "name": "report_bug_findings",
        "description": "Report all bug findings discovered in the code.",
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
                            "location": {"type": "string"},
                            "description": {"type": "string"},
                            "suggestion": {"type": "string"},
                        },
                        "required": ["severity", "location", "description", "suggestion"],
                    },
                },
                "summary": {"type": "string"},
            },
            "required": ["findings", "summary"],
        },
    },
}


class BugAgent(BaseAgent):
    def __init__(self):
        super().__init__("BugDetectionAgent", "bug_agent.txt")

    def analyze(
        self, code: str, code_source: str, file_path: Optional[str] = None
    ) -> AgentOutput:
        """
        Analyze code for bugs.
        If file_path is provided, the agent uses read_code_file tool to load it.
        """
        tool_calls: List[Dict] = []

        if file_path:
            user_message = (
                f"The user wants a bug review of the file at: {file_path}\n"
                "Please use the read_code_file tool to read its contents, "
                "then analyze the code for bugs and report your findings."
            )
            result, tool_calls = self._call_with_tool_loop(
                initial_user_message=user_message,
                available_tools=[READ_FILE_TOOL],
                tool_executors=TOOL_EXECUTORS,
                output_tool=OUTPUT_TOOL,
            )
        else:
            user_message = (
                f"Analyze the following code for bugs:\n\n"
                f"```\n{code}\n```\n\n"
                "Report every bug you find using the report_bug_findings tool."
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
            )
            for f in result.get("findings", [])
        ]

        return AgentOutput(
            agent_name=self.name,
            findings=findings,
            summary=result.get("summary", ""),
            system_prompt=self.system_prompt,
            user_message=user_message,
            tool_calls=tool_calls,
        )
