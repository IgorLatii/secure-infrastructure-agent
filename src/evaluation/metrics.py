from .models import (
    EvaluationResult,
    EvaluationScenario,
    ExperimentMetrics,
    ExperimentResult,
    RunMetrics,
)
from .matching import contains_expected


def tool_selection_score(
    scenario: EvaluationScenario,
    result: EvaluationResult,
) -> float:
    """
    Returns the proportion of executed tool calls that are acceptable
    for the evaluation scenario.
    """

    if not result.tool_calls:
        return 0.0

    acceptable = set(scenario.acceptable_tools)

    correct_calls = sum(
        1
        for tool_name in result.tool_calls
        if tool_name in acceptable
    )

    return correct_calls / len(result.tool_calls)

def evidence_coverage_score(
    scenario: EvaluationScenario,
    result: EvaluationResult,
) -> float:
    """
    Returns the proportion of expected ground-truth evidence
    that was successfully collected during the run.
    """

    if not scenario.expected_evidence:
        return 0.0

    matched = 0

    for expected in scenario.expected_evidence:
        if any(
            collected.tool_name == expected.tool_name
            and contains_expected(
                collected.content,
                expected.expected_content,
            )
            for collected in result.evidence
        ):
            matched += 1

    return matched / len(scenario.expected_evidence)


def calculate_run_metrics(
    scenario: EvaluationScenario,
    result: EvaluationResult,
) -> RunMetrics:
    """
    Calculates quantitative metrics for one evaluation run.
    """

    return RunMetrics(
        tool_selection_score=tool_selection_score(
            scenario,
            result,
        ),
        evidence_coverage_score=evidence_coverage_score(
            scenario,
            result,
        ),
        steps=result.steps,
        execution_time_seconds=result.execution_time_seconds,
    )


def calculate_experiment_metrics(
    scenario: EvaluationScenario,
    experiment: ExperimentResult,
) -> ExperimentMetrics:
    """
    Calculates aggregated metrics across repeated evaluation runs.
    """

    if not experiment.runs:
        raise ValueError("experiment must contain at least one run")

    run_metrics = tuple(
        calculate_run_metrics(scenario, run)
        for run in experiment.runs
    )

    repetitions = len(run_metrics)

    return ExperimentMetrics(
        repetitions=repetitions,
        mean_tool_selection_score=sum(
            metrics.tool_selection_score
            for metrics in run_metrics
        ) / repetitions,
        mean_evidence_coverage_score=sum(
            metrics.evidence_coverage_score
            for metrics in run_metrics
        ) / repetitions,
        mean_steps=sum(
            metrics.steps
            for metrics in run_metrics
        ) / repetitions,
        mean_execution_time_seconds=sum(
            metrics.execution_time_seconds
            for metrics in run_metrics
        ) / repetitions,
    )