import pytest

from src.evaluation.assessment_validator import validate_assessment
from src.evaluation.models import AgentConclusion, StructuredAssessment, CollectedEvidence
from src.evaluation.scenarios.persist_01 import PERSIST_01


def test_assessment_validator_rejects_unknown_conclusion_id():
    assessment = StructuredAssessment(
        conclusions=(
            AgentConclusion(
                conclusion_id="alien_activity",
                status="confirmed",
            ),
        )
    )

    with pytest.raises(ValueError):
        validate_assessment(PERSIST_01, assessment)


def test_assessment_validator_accepts_valid_assessment():
    assessment = StructuredAssessment(
        conclusions=(
            AgentConclusion(
                conclusion_id="persistence",
                status="confirmed",
                evidence=("E1",),
            ),
            AgentConclusion(
                conclusion_id="maliciousness",
                status="not_established",
            ),
        )
    )

    collected_evidence = (
        CollectedEvidence(
            evidence_id="E1",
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
    )

    validate_assessment(
        PERSIST_01,
        assessment,
        collected_evidence,
    )


def test_assessment_validator_rejects_unknown_evidence_id():
    assessment = StructuredAssessment(
        conclusions=(
            AgentConclusion(
                conclusion_id="persistence",
                status="confirmed",
                evidence=("invented_evidence",),
            ),
        )
    )
    collected_evidence = (
        CollectedEvidence(
            evidence_id="E1",
            tool_name="get_scheduled_tasks",
            content={"tasks": []},
        ),
    )

    with pytest.raises(ValueError):
        validate_assessment(
            PERSIST_01,
            assessment,
            collected_evidence,
        )