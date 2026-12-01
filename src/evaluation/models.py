from dataclasses import dataclass


@dataclass(frozen=True)
class EvaluationScenario:
    """
    Defines a controlled evaluation scenario with predefined ground truth.
    """

    scenario_id: str
    request: str
    expected_facts: tuple[str, ...]
    acceptable_tools: tuple[str, ...]
    forbidden_claims: tuple[str, ...] = ()


@dataclass(frozen=True)
class EvaluationResult:
    """
    Captures the observable result of one evaluation scenario run.
    """

    scenario_id: str
    final_answer: str
    tool_calls: tuple[str, ...]
    steps: int
    execution_time_seconds: float