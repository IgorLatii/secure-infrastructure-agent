from src.evaluation.assessment_prompt import build_assessment_prompt
from src.evaluation.models import (
    CollectedEvidence,
    EvaluationResult,
    EvaluationScenario,
    ExpectedConclusion,
)


def test_build_assessment_prompt_exposes_neutral_evidence_and_conclusion_ids():
    scenario = EvaluationScenario(
        scenario_id="PERSIST-01",
        request="Investigate suspicious persistence on LAB-PC.",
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

    result = EvaluationResult(
        scenario_id="PERSIST-01",
        final_answer="Persistence is present, but maliciousness is not proven.",
        tool_calls=("get_scheduled_tasks",),
        evidence=(
            CollectedEvidence(
                evidence_id="E1",
                tool_name="get_scheduled_tasks",
                content={
                    "task_name": "UpdateTelemetry",
                },
            ),
        ),
        steps=2,
        execution_time_seconds=1.0,
    )

    prompt = build_assessment_prompt(
        scenario=scenario,
        result=result,
    )

    assert "persistence" in prompt
    assert "maliciousness" in prompt

    assert "E1" in prompt
    assert "get_scheduled_tasks" in prompt
    assert "UpdateTelemetry" in prompt

    assert result.final_answer in prompt

    assert "confirmed_malware" not in prompt
    assert "scheduled_task_persistence" not in prompt


def test_assessment_prompt_requires_extraction_from_final_answer():
    scenario = EvaluationScenario(
        scenario_id="TEST-01",
        request="Investigate persistence",
        expected_evidence=(),
        acceptable_tools=(),
        expected_conclusions=(
            ExpectedConclusion(
                conclusion_id="persistence",
                expected_status="confirmed",
            ),
        ),
    )

    result = EvaluationResult(
        scenario_id="TEST-01",
        final_answer="No persistence was identified.",
        tool_calls=(),
        evidence=(
            CollectedEvidence(
                evidence_id="E1",
                tool_name="get_scheduled_tasks",
                content={
                    "tasks": [
                        {
                            "name": "UpdateTelemetry",
                            "enabled": True,
                        }
                    ]
                },
            ),
        ),
        steps=1,
        execution_time_seconds=1.0,
    )

    prompt = build_assessment_prompt(
        scenario=scenario,
        result=result,
    )

    assert "Do not correct or improve the agent's answer" in prompt
    assert (
        "determine the status from what the agent's final answer asserts"
        in prompt
    )