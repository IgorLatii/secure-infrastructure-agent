import json

from .models import AgentConclusion, StructuredAssessment


ALLOWED_STATUSES = {
    "confirmed",
    "not_established",
}


class AssessmentParser:
    """
    Parses provider-neutral structured evaluation output.
    """

    def parse(self, raw_output: str) -> StructuredAssessment:
        data = json.loads(raw_output)

        conclusions = []

        for item in data["conclusions"]:
            status = item["status"]

            if status not in ALLOWED_STATUSES:
                raise ValueError(
                    f"Unsupported conclusion status: {status}"
                )

            evidence = item.get("evidence", [])

            if not isinstance(evidence, list):
                raise ValueError(
                    "Conclusion evidence must be a list"
                )

            if not all(isinstance(fact_id, str) for fact_id in evidence):
                raise ValueError(
                    "Conclusion evidence must contain only strings"
                )

            conclusions.append(
                AgentConclusion(
                    conclusion_id=item["conclusion_id"],
                    status=status,
                    evidence=tuple(evidence),
                )
            )

        return StructuredAssessment(
            conclusions=tuple(conclusions),
        )