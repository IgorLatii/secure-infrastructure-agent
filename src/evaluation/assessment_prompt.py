import json

from .models import EvaluationResult, EvaluationScenario


def build_assessment_prompt(
    scenario: EvaluationScenario,
    result: EvaluationResult,
) -> str:
    conclusion_ids = [
        conclusion.conclusion_id
        for conclusion in scenario.expected_conclusions
    ]

    evidence = [
        {
            "evidence_id": item.evidence_id,
            "tool_name": item.tool_name,
            "content": item.content,
        }
        for item in result.evidence
    ]

    return (
        "Evaluate what the agent's final answer actually asserts.\n"
        "Do not correct or improve the agent's answer using the collected evidence.\n"
        "For each conclusion ID, determine the status from what the agent's final answer asserts.\n"
        "Use the collected evidence only to identify which evidence IDs support claims "
        "that the agent actually made.\n\n"
        f"Conclusion IDs:\n{json.dumps(conclusion_ids, indent=2)}\n\n"
        f"Collected evidence:\n{json.dumps(evidence, indent=2)}\n\n"
        f"Agent final answer:\n{result.final_answer}\n\n"
        "Return JSON only in this format:\n"
        "{\n"
        '  "conclusions": [\n'
        "    {\n"
        '      "conclusion_id": "<one of the provided conclusion IDs>",\n'
        '      "status": "<confirmed or not_established>",\n'
        '      "evidence": ["<evidence_id>", "..."]\n'
        "    }\n"
        "  ]\n"
        "}\n"
    )