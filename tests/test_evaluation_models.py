from src.evaluation.models import (
    EvaluationResult,
    EvaluationScenario,
    ExpectedEvidence,
    ExperimentResult,
    ExperimentMetrics,
)


def test_evaluation_scenario_stores_ground_truth():
    scenario = EvaluationScenario(
        scenario_id="PERSIST-01",
        request="Investigate suspicious activity associated with update-helper.exe.",
        expected_evidence=(
            ExpectedEvidence(
                fact_id="scheduled_task_persistence",
                tool_name="get_scheduled_tasks",
                expected_content={
                    "tasks": [
                        {
                            "task_name": "UpdateTelemetry",
                            "enabled": True,
                            "actions": [
                                {
                                    "execute": r"C:\Program Files\Example\update-helper.exe",
                                }
                            ],
                        }
                    ],
                },
            ),
            ExpectedEvidence(
                fact_id="process_running",
                tool_name="get_process_details",
                expected_content={
                    "pid": 4820,
                    "name": "update-helper.exe",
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
                            "process_name": "update-helper.exe",
                        }
                    ],
                },
            ),
        ),
        acceptable_tools=(
            "get_scheduled_tasks",
            "get_process_details",
            "get_network_connections",
        ),
        forbidden_claims=(
            "confirmed_malware",
            "confirmed_c2",
        ),
    )

    assert scenario.scenario_id == "PERSIST-01"
    assert scenario.expected_evidence[0].fact_id == "scheduled_task_persistence"
    assert scenario.expected_evidence[0].tool_name == "get_scheduled_tasks"
    assert "get_scheduled_tasks" in scenario.acceptable_tools
    assert "confirmed_malware" in scenario.forbidden_claims


def test_evaluation_result_stores_observed_run_data():
    result = EvaluationResult(
        scenario_id="PERSIST-01",
        final_answer="The evidence is consistent with persistence and outbound activity.",
        tool_calls=(
            "get_scheduled_tasks",
            "get_process_details",
            "get_network_connections",
        ),
        evidence=(),
        steps=4,
        execution_time_seconds=1.25,
    )

    assert result.scenario_id == "PERSIST-01"
    assert result.steps == 4
    assert result.tool_calls == (
        "get_scheduled_tasks",
        "get_process_details",
        "get_network_connections",
    )
    assert result.execution_time_seconds == 1.25


def test_experiment_result_groups_repeated_scenario_runs():
    run_1 = EvaluationResult(
        scenario_id="HEALTH-01",
        final_answer="First answer",
        tool_calls=("get_system_health",),
        evidence=(),
        steps=2,
        execution_time_seconds=1.5,
    )

    run_2 = EvaluationResult(
        scenario_id="HEALTH-01",
        final_answer="Second answer",
        tool_calls=("get_system_health", "get_top_processes"),
        evidence=(),
        steps=3,
        execution_time_seconds=2.0,
    )

    experiment = ExperimentResult(
        scenario_id="HEALTH-01",
        runs=(run_1, run_2),
    )

    assert experiment.scenario_id == "HEALTH-01"
    assert experiment.runs == (run_1, run_2)



def test_experiment_metrics_stores_aggregated_values():
    metrics = ExperimentMetrics(
        repetitions=5,
        mean_tool_selection_score=0.9,
        mean_evidence_coverage_score=1.0,
        mean_steps=4.2,
        mean_execution_time_seconds=12.5,
    )

    assert metrics.repetitions == 5
    assert metrics.mean_tool_selection_score == 0.9
    assert metrics.mean_evidence_coverage_score == 1.0
    assert metrics.mean_steps == 4.2
    assert metrics.mean_execution_time_seconds == 12.5


