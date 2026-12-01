import pytest
from src.evaluation.metrics import (
    evidence_coverage_score,
    tool_selection_score,
)
from src.evaluation.models import (
    CollectedEvidence,
    EvaluationResult,
    EvaluationScenario,
    ExpectedEvidence,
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
                tool_name="get_process_details",
                content={
                    "name": "update-helper.exe",
                    "pid": 4820,
                    "parent_pid": 1200,
                },
            ),
            CollectedEvidence(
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
                tool_name="get_scheduled_tasks",
                content={"tasks": [{"task_name": "UpdateTelemetry"}]},
            ),
            CollectedEvidence(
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