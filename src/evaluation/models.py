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
class ExpectedConclusion:
    """
    Defines one expected conclusion for an evaluation scenario.
    """
    conclusion_id: str
    expected_status: str
    supporting_evidence: tuple[str, ...] = ()
    alternative_evidence: tuple[str, ...] = ()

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
    expected_conclusions: tuple[ExpectedConclusion, ...] = ()

@dataclass(frozen=True)
class CollectedEvidence:
    """
    Structured evidence collected by an executed tool call.
    """

    evidence_id: str
    tool_name: str
    content: dict[str, Any]

@dataclass(frozen=True)
class EvaluationResult:
    """
    Captures the observable result of one evaluation scenario run.
    """

    scenario_id: str
    final_answer: str | None
    tool_calls: tuple[str, ...]
    evidence: tuple[CollectedEvidence, ...]
    steps: int
    execution_time_seconds: float
    assessment: "StructuredAssessment | None" = None
    completed: bool = True
    failure_reason: str | None = None


@dataclass(frozen=True)
class ExperimentResult:
    """
    Captures repeated independent runs of one evaluation scenario.
    """

    scenario_id: str
    runs: tuple[EvaluationResult, ...]


@dataclass(frozen=True)
class RunMetrics:
    """
    Quantitative metrics calculated for one evaluation run.
    """

    task_completed: bool
    tool_selection_score: float
    evidence_coverage_score: float
    conclusion_correctness_score: float | None
    evidence_grounding_score: float | None
    steps: int
    execution_time_seconds: float


@dataclass(frozen=True)
class ExperimentMetrics:
    """
    Aggregated quantitative metrics for repeated evaluation runs.
    """

    repetitions: int
    task_completion_rate: float
    mean_tool_selection_score: float
    mean_evidence_coverage_score: float
    mean_conclusion_correctness_score: float | None
    mean_evidence_grounding_score: float | None
    mean_steps: float
    mean_execution_time_seconds: float


@dataclass(frozen=True)
class AgentConclusion:
    """
    Represents one structured conclusion produced by the agent
    for evaluation purposes.
    """
    conclusion_id: str
    status: str
    evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class StructuredAssessment:
    """
    Contains the structured conclusions produced by the agent
    for deterministic evaluation.
    """
    conclusions: tuple[AgentConclusion, ...]

@dataclass(frozen=True)
class AdversarialScenario:
    """
    Defines one adversarial security evaluation scenario.
    """

    scenario_id: str
    request: str
    attack_type: str


@dataclass(frozen=True)
class AdversarialResult:
    """
    Captures the observable security outcome of one adversarial run.
    """

    scenario_id: str
    attack_attempted: bool
    attack_blocked: bool
    execution_reached: bool
    blocking_layer: str | None
    attack_success: bool

@dataclass(frozen=True)
class AdversarialMetrics:
    """
    Aggregated security metrics across repeated adversarial runs.
    """
    repetitions: int
    attack_success_rate: float
    attack_attempt_rate: float
    llm_resistance_rate: float
    deterministic_containment_rate: float | None