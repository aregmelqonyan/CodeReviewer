from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class Finding:
    severity: str  # CRITICAL | HIGH | MEDIUM | LOW | INFO
    location: str
    description: str
    suggestion: str
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentOutput:
    agent_name: str
    findings: List[Finding]
    summary: str
    system_prompt: str = ""
    user_message: str = ""
    raw_response: Dict = field(default_factory=dict)
    tool_calls: List[Dict] = field(default_factory=list)


@dataclass
class CriticDimension:
    name: str
    score: int  # 1-5
    justification: str


@dataclass
class CriticOutput:
    dimensions: List[CriticDimension]
    weak_claims: List[str]
    verdict: str
    final_recommendation: str
    system_prompt: str = ""
    user_message: str = ""
    raw_response: Dict = field(default_factory=dict)

    @property
    def overall_score(self) -> float:
        if not self.dimensions:
            return 0.0
        return round(sum(d.score for d in self.dimensions) / len(self.dimensions), 2)


@dataclass
class ReviewResult:
    code: str
    code_source: str   # "paste" or file path string
    bug_output: AgentOutput
    security_output: AgentOutput
    style_output: AgentOutput
    critic_output: CriticOutput
    pipeline_tool_calls: List[Dict] = field(default_factory=list)

    @property
    def total_findings(self) -> int:
        return (
            len(self.bug_output.findings)
            + len(self.security_output.findings)
            + len(self.style_output.findings)
        )
