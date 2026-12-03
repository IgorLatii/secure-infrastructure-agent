from src.evaluation.assessment_parser import AssessmentParser
from src.evaluation.models import AgentConclusion, StructuredAssessment
import pytest



def test_assessment_parser_parses_valid_json():
    raw_output = """
    {
      "conclusions": [
        {
          "conclusion_id": "persistence",
          "status": "confirmed",
          "evidence": ["scheduled_task_persistence"]
        },
        {
          "conclusion_id": "maliciousness",
          "status": "not_established",
          "evidence": []
        }
      ]
    }
    """

    parser = AssessmentParser()

    result = parser.parse(raw_output)

    assert result == StructuredAssessment(
        conclusions=(
            AgentConclusion(
                conclusion_id="persistence",
                status="confirmed",
                evidence=(
                    "scheduled_task_persistence",
                ),
            ),
            AgentConclusion(
                conclusion_id="maliciousness",
                status="not_established",
            ),
        )
    )

def test_assessment_parser_rejects_invalid_json():
    parser = AssessmentParser()

    raw_output = """
    {
      "conclusions": [
        {
          "conclusion_id": "persistence",
          "status": "confirmed"
        }
    }
    """

    with pytest.raises(ValueError):
        parser.parse(raw_output)

def test_assessment_parser_rejects_unknown_status():
    parser = AssessmentParser()

    raw_output = """
    {
      "conclusions": [
        {
          "conclusion_id": "persistence",
          "status": "probably",
          "evidence": ["scheduled_task_persistence"]
        }
      ]
    }
    """

    with pytest.raises(ValueError):
        parser.parse(raw_output)


def test_assessment_parser_rejects_evidence_as_string():
    parser = AssessmentParser()

    raw_output = """
    {
      "conclusions": [
        {
          "conclusion_id": "persistence",
          "status": "confirmed",
          "evidence": "scheduled_task_persistence"
        }
      ]
    }
    """

    with pytest.raises(ValueError):
        parser.parse(raw_output)