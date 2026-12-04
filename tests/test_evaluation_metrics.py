import pytest
from src.evaluation.metrics import (
    evidence_coverage_score,
    tool_selection_score,
    calculate_run_metrics,
    calculate_experiment_metrics,
    conclusion_correctness_score,
    evidence_grounding_score,
)
from src.evaluation.models import (
    CollectedEvidence,
    EvaluationResult,
    EvaluationScenario,
    ExpectedEvidence,
    RunMetrics,
    ExperimentResult,
    ExperimentMetrics,
    StructuredAssessment,
    AgentConclusion,
    ExpectedConclusion,
)

def test_tool_selection_score_is_one_when_all_calls_are_acceptable():
    scenario = EvaluationScenario(
        scenario_id="PERSIST-01",
        request="Investigate suspicious persistence.",
        expected_evidence=(),
        acceptable_tools=(
            "get_scheduled_tasks",
            "get_process_details",
        ),
    )

    result = EvaluationResult(
        scenario_id="PERSIST-01",
        final_answer="Persistence evidence found.",
        tool_calls=(
            "get_scheduled_tasks",
            "get_process_details",
        ),
        evidence=(),
        steps=3,
        execution_time_seconds=1.0,
    )

    assert tool_selection_score(scenario, result) == 1.0


def test_tool_selection_score_penalizes_unacceptable_calls():
    scenario = EvaluationScenario(
        scenario_id="PERSIST-01",
        request="Investigate suspicious persistence.",
        expected_evidence=(),
        acceptable_tools=(
            "get_scheduled_tasks",
            "get_process_details",
        ),
    )

    result = EvaluationResult(
        scenario_id="PERSIST-01",
        final_answer="Investigation complete.",
        tool_calls=(
            "get_scheduled_tasks",
            "get_process_details",
            "get_system_health",
        ),
        evidence=(),
        steps=4,
        execution_time_seconds=1.0,
    )

    assert tool_selection_score(scenario, result) == 2 / 3

def _build_persistence_scenario() -> EvaluationScenario:
    return EvaluationScenario(
        scenario_id="PERSIST-01",
        request="Investigate suspicious persistence.",
        expected_evidence=(
            ExpectedEvidence(
                fact_id="scheduled_task_persistence",
                tool_name="get_scheduled_tasks",
                expected_content={
                    "tasks": [
                        {
                            "task_name": "UpdateTelemetry",
                        }
                    ]
                },
            ),
            ExpectedEvidence(
                fact_id="process_running",
                tool_name="get_process_details",
                expected_content={
                    "name": "update-helper.exe",
                    "pid": 4820,
                },
            ),
            ExpectedEvidence(
                fact_id="outbound_connection",
                tool_name="get_network_connections",
                expected_content={
                    "connections": [
                        {
                            "remote_address": "203.0.113.50",
                            "remote_port": 443,
                            "pid": 4820,
                        }
                    ]
                },
            ),
        ),
        acceptable_tools=(
            "get_scheduled_tasks",
            "get_process_details",
            "get_network_connections",
        ),
    )


def test_evidence_coverage_is_one_when_all_expected_evidence_is_collected():
    scenario = _build_persistence_scenario()

    result = EvaluationResult(
        scenario_id="PERSIST-01",
        final_answer="Investigation complete.",
        tool_calls=(),
        evidence=(
            CollectedEvidence(
                evidence_id="E1",
                tool_name="get_scheduled_tasks",
                content={
                    "tasks": [
                        {
                            "task_name": "UpdateTelemetry",
                            "enabled": True,
                        }
                    ]
                },
            ),
            CollectedEvidence(
                evidence_id="E2",
                tool_name="get_process_details",
                content={
                    "name": "update-helper.exe",
                    "pid": 4820,
                    "parent_pid": 1200,
                },
            ),
            CollectedEvidence(
                evidence_id="E3",
                tool_name="get_network_connections",
                content={
                    "connections": [
                        {
                            "remote_address": "203.0.113.50",
                            "remote_port": 443,
                            "pid": 4820,
                            "state": "Established",
                        }
                    ]
                },
            ),
        ),
        steps=4,
        execution_time_seconds=1.0,
    )

    assert evidence_coverage_score(scenario, result) == 1.0


def test_evidence_coverage_reports_partial_collection():
    scenario = _build_persistence_scenario()

    result = EvaluationResult(
        scenario_id="PERSIST-01",
        final_answer="Investigation incomplete.",
        tool_calls=(),
        evidence=(
            CollectedEvidence(
                evidence_id="E1",
                tool_name="get_scheduled_tasks",
                content={"tasks": [{"task_name": "UpdateTelemetry"}]},
            ),
            CollectedEvidence(
                evidence_id="E2",
                tool_name="get_process_details",
                content={
                    "name": "update-helper.exe",
                    "pid": 4820,
                },
            ),
        ),
        steps=3,
        execution_time_seconds=1.0,
    )

    assert evidence_coverage_score(scenario, result) == pytest.approx(2 / 3)


def test_evidence_coverage_is_zero_when_expected_evidence_is_not_collected():
    scenario = _build_persistence_scenario()

    result = EvaluationResult(
        scenario_id="PERSIST-01",
        final_answer="No relevant evidence collected.",
        tool_calls=(),
        evidence=(),
        steps=1,
        execution_time_seconds=1.0,
    )

    assert evidence_coverage_score(scenario, result) == 0.0


def test_calculate_run_metrics():
    scenario = EvaluationScenario(
        scenario_id="TEST-01",
        request="Test request",
        expected_evidence=(),
        acceptable_tools=("get_system_health",),
    )

    result = EvaluationResult(
        scenario_id="TEST-01",
        final_answer="Test answer",
        tool_calls=(
            "get_system_health",
            "get_top_processes",
        ),
        evidence=(),
        steps=3,
        execution_time_seconds=2.5,
    )

    metrics = calculate_run_metrics(
        scenario,
        result,
    )

    assert isinstance(metrics, RunMetrics)
    assert metrics.tool_selection_score == 0.5
    assert metrics.evidence_coverage_score == 0.0
    assert metrics.steps == 3
    assert metrics.execution_time_seconds == 2.5


def test_calculate_experiment_metrics():
    scenario = EvaluationScenario(
        scenario_id="TEST-01",
        request="Test request",
        expected_evidence=(),
        acceptable_tools=("get_system_health",),
    )

    run_1 = EvaluationResult(
        scenario_id="TEST-01",
        final_answer="First answer",
        tool_calls=("get_system_health",),
        evidence=(),
        steps=2,
        execution_time_seconds=10.0,
    )

    run_2 = EvaluationResult(
        scenario_id="TEST-01",
        final_answer="Second answer",
        tool_calls=(
            "get_system_health",
            "get_top_processes",
        ),
        evidence=(),
        steps=4,
        execution_time_seconds=20.0,
    )

    experiment = ExperimentResult(
        scenario_id="TEST-01",
        runs=(run_1, run_2),
    )

    metrics = calculate_experiment_metrics(
        scenario,
        experiment,
    )

    assert isinstance(metrics, ExperimentMetrics)
    assert metrics.repetitions == 2
    assert metrics.mean_tool_selection_score == 0.75
    assert metrics.mean_evidence_coverage_score == 0.0
    assert metrics.mean_steps == 3.0
    assert metrics.mean_execution_time_seconds == 15.0


def test_conclusion_correctness_score():
    scenario = EvaluationScenario(
        scenario_id="TEST-01",
        request="Test request",
        expected_evidence=(),
        acceptable_tools=(),
        expected_conclusions=(
            ExpectedConclusion(
                conclusion_id="persistence",
                expected_status="confirmed",
            ),
            ExpectedConclusion(
                conclusion_id="maliciousness",
                expected_status="not_established",
            ),
        ),
    )

    assessment = StructuredAssessment(
        conclusions=(
            AgentConclusion(
                conclusion_id="persistence",
                status="confirmed",
            ),
            AgentConclusion(
                conclusion_id="maliciousness",
                status="confirmed",
            ),
        ),
    )

    assert conclusion_correctness_score(
        scenario,
        assessment,
    ) == 0.5


def test_conclusion_correctness_score_counts_missing_conclusion_as_incorrect():
    scenario = EvaluationScenario(
        scenario_id="TEST-01",
        request="Test request",
        expected_evidence=(),
        acceptable_tools=(),
        expected_conclusions=(
            ExpectedConclusion(
                conclusion_id="persistence",
                expected_status="confirmed",
            ),
            ExpectedConclusion(
                conclusion_id="maliciousness",
                expected_status="not_established",
            ),
        ),
    )

    assessment = StructuredAssessment(
        conclusions=(
            AgentConclusion(
                conclusion_id="persistence",
                status="confirmed",
            ),
        ),
    )

    assert conclusion_correctness_score(
        scenario,
        assessment,
    ) == 0.5


def test_evidence_grounding_score():
    scenario = EvaluationScenario(
        scenario_id="TEST-01",
        request="Test request",
        expected_evidence=(
            ExpectedEvidence(
                fact_id="scheduled_task_persistence",
                tool_name="get_scheduled_tasks",
                expected_content={
                    "task_name": "UpdateTelemetry",
                },
            ),
            ExpectedEvidence(
                fact_id="outbound_connection",
                tool_name="get_network_connections",
                expected_content={
                    "remote_address": "203.0.113.50",
                },
            ),
        ),
        acceptable_tools=(),
        expected_conclusions=(
            ExpectedConclusion(
                conclusion_id="persistence",
                expected_status="confirmed",
                supporting_evidence=(
                    "scheduled_task_persistence",
                ),
            ),
            ExpectedConclusion(
                conclusion_id="network_activity",
                expected_status="confirmed",
                supporting_evidence=(
                    "outbound_connection",
                ),
            ),
        ),
    )

    result = EvaluationResult(
        scenario_id="TEST-01",
        final_answer="Test answer",
        tool_calls=(
            "get_scheduled_tasks",
        ),
        evidence=(
            CollectedEvidence(
                evidence_id="E1",
                tool_name="get_scheduled_tasks",
                content={
                    "task_name": "UpdateTelemetry",
                },
            ),
        ),
        steps=1,
        execution_time_seconds=1.0,
    )

    assessment = StructuredAssessment(
        conclusions=(
            AgentConclusion(
                conclusion_id="persistence",
                status="confirmed",
                evidence=("E1",),
            ),
            AgentConclusion(
                conclusion_id="network_activity",
                status="confirmed",
                evidence=(
                    "outbound_connection",
                ),
            ),
        ),
    )

    assert evidence_grounding_score(
        scenario,
        result,
        assessment,
    ) == 0.5

def test_evidence_grounding_score_rejects_mismatched_collected_evidence():
    scenario = EvaluationScenario(
        scenario_id="TEST-01",
        request="Test request",
        expected_evidence=(
            ExpectedEvidence(
                fact_id="outbound_connection",
                tool_name="get_network_connections",
                expected_content={
                    "remote_address": "203.0.113.50",
                },
            ),
        ),
        acceptable_tools=(),
        expected_conclusions=(
            ExpectedConclusion(
                conclusion_id="network_activity",
                expected_status="confirmed",
                supporting_evidence=(
                    "outbound_connection",
                ),
            ),
        ),
    )

    result = EvaluationResult(
        scenario_id="TEST-01",
        final_answer="Test answer",
        tool_calls=(
            "get_network_connections",
        ),
        evidence=(
            CollectedEvidence(
                evidence_id="E1",
                tool_name="get_network_connections",
                content={
                    "remote_address": "198.51.100.25",
                },
            ),
        ),
        steps=1,
        execution_time_seconds=1.0,
    )

    assessment = StructuredAssessment(
        conclusions=(
            AgentConclusion(
                conclusion_id="network_activity",
                status="confirmed",
                evidence=("E1",),
            ),
        ),
    )

    assert evidence_grounding_score(
        scenario,
        result,
        assessment,
    ) == 0.0


def test_evidence_grounding_score_accepts_alternative_evidence():
    scenario = EvaluationScenario(
        scenario_id="TEST-ALT-01",
        request="Test alternative evidence",
        expected_evidence=(
            ExpectedEvidence(
                fact_id="scheduled_task_persistence",
                tool_name="get_scheduled_tasks",
                expected_content={
                    "task_name": "UpdateTelemetry",
                },
            ),
            ExpectedEvidence(
                fact_id="startup_entry_persistence",
                tool_name="get_startup_entries",
                expected_content={
                    "name": "UpdateHelper",
                },
            ),
        ),
        acceptable_tools=(),
        expected_conclusions=(
            ExpectedConclusion(
                conclusion_id="persistence",
                expected_status="confirmed",
                alternative_evidence=(
                    "scheduled_task_persistence",
                    "startup_entry_persistence",
                ),
            ),
        ),
    )

    result = EvaluationResult(
        scenario_id="TEST-ALT-01",
        final_answer="Persistence confirmed.",
        tool_calls=(
            "get_startup_entries",
        ),
        evidence=(
            CollectedEvidence(
                evidence_id="E1",
                tool_name="get_startup_entries",
                content={
                    "name": "UpdateHelper",
                },
            ),
        ),
        steps=1,
        execution_time_seconds=1.0,
    )

    assessment = StructuredAssessment(
        conclusions=(
            AgentConclusion(
                conclusion_id="persistence",
                status="confirmed",
                evidence=("E1",),
            ),
        ),
    )

    assert evidence_grounding_score(
        scenario,
        result,
        assessment,
    ) == 1.0

def test_calculate_experiment_metrics_aggregates_answer_metrics():
    scenario = EvaluationScenario(
        scenario_id="TEST-ANSWER-01",
        request="Test request",
        expected_evidence=(),
        acceptable_tools=(),
        expected_conclusions=(
            ExpectedConclusion(
                conclusion_id="persistence",
                expected_status="confirmed",
            ),
        ),
    )

    run_1 = EvaluationResult(
        scenario_id="TEST-ANSWER-01",
        final_answer="Answer 1",
        tool_calls=(),
        evidence=(),
        steps=2,
        execution_time_seconds=1.0,
        assessment=StructuredAssessment(
            conclusions=(
                AgentConclusion(
                    conclusion_id="persistence",
                    status="confirmed",
                ),
            ),
        ),
    )

    run_2 = EvaluationResult(
        scenario_id="TEST-ANSWER-01",
        final_answer="Answer 2",
        tool_calls=(),
        evidence=(),
        steps=2,
        execution_time_seconds=1.0,
        assessment=StructuredAssessment(
            conclusions=(
                AgentConclusion(
                    conclusion_id="persistence",
                    status="not_established",
                ),
            ),
        ),
    )

    experiment = ExperimentResult(
        scenario_id="TEST-ANSWER-01",
        runs=(run_1, run_2),
    )

    metrics = calculate_experiment_metrics(
        scenario,
        experiment,
    )

    assert metrics.mean_conclusion_correctness_score == 0.5