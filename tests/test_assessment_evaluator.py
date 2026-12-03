import pytest

from src.agent.llm import AgentLLM
from src.agent.models import ToolCall, ToolDefinition, ToolResult

from src.evaluation.assessment_evaluator import AssessmentEvaluator
from src.evaluation.models import (
    CollectedEvidence,
    EvaluationResult,
    EvaluationScenario,
    ExpectedConclusion,
)


class FakeAssessmentLLM(AgentLLM):
    async def decide(
        self,
        user_request: str,
        tool_definitions: list[ToolDefinition],
        tool_results: list[ToolResult],
    ) -> ToolCall | str:
        return """
        {
          "conclusions": [
            {
              "conclusion_id": "persistence",
              "status": "confirmed",
              "evidence": ["E1"]
            }
          ]
        }
        """


@pytest.mark.anyio
async def test_assessment_evaluator_returns_validated_assessment():
    scenario = EvaluationScenario(
        scenario_id="PERSIST-01",
        request="Investigate persistence.",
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
        scenario_id="PERSIST-01",
        final_answer="Persistence was identified.",
        tool_calls=("get_scheduled_tasks",),
        evidence=(
            CollectedEvidence(
                evidence_id="E1",
                tool_name="get_scheduled_tasks",
                content={"task_name": "UpdateTelemetry"},
            ),
        ),
        steps=2,
        execution_time_seconds=1.0,
    )

    evaluator = AssessmentEvaluator(
        llm=FakeAssessmentLLM(),
    )

    assessment = await evaluator.evaluate(
        scenario=scenario,
        result=result,
    )

    assert assessment.conclusions[0].conclusion_id == "persistence"
    assert assessment.conclusions[0].status == "confirmed"
    assert assessment.conclusions[0].evidence == ("E1",)