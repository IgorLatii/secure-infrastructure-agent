from .models import EvaluationResult, EvaluationScenario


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