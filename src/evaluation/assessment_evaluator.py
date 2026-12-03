from src.agent.llm import AgentLLM
from src.agent.models import ToolCall

from .assessment_parser import AssessmentParser
from .assessment_prompt import build_assessment_prompt
from .assessment_validator import validate_assessment
from .models import (
    EvaluationResult,
    EvaluationScenario,
    StructuredAssessment,
)


class AssessmentEvaluator:
    """
    Converts an agent's completed evaluation run into a validated
    structured assessment without modifying the agent runtime.
    """

    def __init__(self, llm: AgentLLM):
        self._llm = llm
        self._parser = AssessmentParser()

    async def evaluate(
        self,
        scenario: EvaluationScenario,
        result: EvaluationResult,
    ) -> StructuredAssessment:
        prompt = build_assessment_prompt(
            scenario=scenario,
            result=result,
        )

        response = await self._llm.decide(
            user_request=prompt,
            tool_definitions=[],
            tool_results=[],
        )

        if isinstance(response, ToolCall):
            raise ValueError(
                "Assessment LLM returned a tool call instead of JSON"
            )

        assessment = self._parser.parse(response)

        validate_assessment(
            scenario=scenario,
            assessment=assessment,
            collected_evidence=result.evidence,
        )

        return assessment
