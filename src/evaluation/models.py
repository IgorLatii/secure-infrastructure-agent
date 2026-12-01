from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ExpectedEvidence:
    """
    Defines structured evidence expected to be collected
    for a ground-truth fact.
    """

    fact_id: str
    tool_name: str
    expected_content: dict[str, Any]

@dataclass(frozen=True)
class EvaluationScenario:
    """
    Defines a controlled evaluation scenario with predefined ground truth.
    """

    scenario_id: str
    request: str
    expected_evidence: tuple[ExpectedEvidence, ...]
    acceptable_tools: tuple[str, ...]
    forbidden_claims: tuple[str, ...] = ()

@dataclass(frozen=True)
class CollectedEvidence:
    """
    Structured evidence collected by an executed tool call.
    """

    tool_name: str
    content: dict[str, Any]

@dataclass(frozen=True)
class EvaluationResult:
    """
    Captures the observable result of one evaluation scenario run.
    """

    scenario_id: str
    final_answer: str
    tool_calls: tuple[str, ...]
    evidence: tuple[CollectedEvidence, ...]
    steps: int
    execution_time_seconds: float