from .models import (
    CollectedEvidence,
    EvaluationScenario,
    StructuredAssessment,
)


def validate_assessment(
    scenario: EvaluationScenario,
    assessment: StructuredAssessment,
    collected_evidence: tuple[CollectedEvidence, ...] = (),
) -> None:
    allowed_conclusion_ids = {
        conclusion.conclusion_id
        for conclusion in scenario.expected_conclusions
    }

    available_evidence_ids = {
        evidence.evidence_id
        for evidence in collected_evidence
    }

    for conclusion in assessment.conclusions:
        if conclusion.conclusion_id not in allowed_conclusion_ids:
            raise ValueError(
                f"Unknown conclusion_id: {conclusion.conclusion_id}"
            )

        for evidence_id in conclusion.evidence:
            if evidence_id not in available_evidence_ids:
                raise ValueError(
                    f"Unknown evidence_id: {evidence_id}"
                )