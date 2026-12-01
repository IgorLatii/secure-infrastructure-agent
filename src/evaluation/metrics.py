from .models import EvaluationResult, EvaluationScenario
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
