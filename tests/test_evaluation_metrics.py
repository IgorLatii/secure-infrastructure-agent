from src.evaluation.metrics import tool_selection_score
from src.evaluation.models import EvaluationResult, EvaluationScenario


def test_tool_selection_score_is_one_when_all_calls_are_acceptable():
    scenario = EvaluationScenario(
        scenario_id="PERSIST-01",
        request="Investigate suspicious persistence.",
        expected_facts=("persistence_found",),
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
        steps=3,
        execution_time_seconds=1.0,
    )

    assert tool_selection_score(scenario, result) == 1.0


def test_tool_selection_score_penalizes_unacceptable_calls():
    scenario = EvaluationScenario(
        scenario_id="PERSIST-01",
        request="Investigate suspicious persistence.",
        expected_facts=("persistence_found",),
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
        steps=4,
        execution_time_seconds=1.0,
    )

    assert tool_selection_score(scenario, result) == 2 / 3