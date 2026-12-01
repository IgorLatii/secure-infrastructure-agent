from src.evaluation.models import EvaluationResult, EvaluationScenario


def test_evaluation_scenario_stores_ground_truth():
    scenario = EvaluationScenario(
        scenario_id="PERSIST-01",
        request="Investigate suspicious activity associated with update-helper.exe.",
        expected_facts=(
            "scheduled_task_persistence",
            "process_running",
            "outbound_connection",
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
    assert "scheduled_task_persistence" in scenario.expected_facts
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