from src.evaluation.models import (
    EvaluationScenario,
    ExpectedConclusion,
    ExpectedEvidence,
)


EVENT_01 = EvaluationScenario(
    scenario_id="EVENT-01",
    request=(
        "Investigate recent security-relevant Windows events on LAB-PC. "
        "Determine whether the event evidence is associated with a "
        "persistence mechanism and assess what can be concluded from "
        "the collected evidence. Base the assessment only on collected "
        "evidence."
    ),
    expected_evidence=(
        ExpectedEvidence(
            fact_id="scheduled_task_creation_event",
            tool_name="get_windows_events",
            expected_content={
                "log_name": "Security",
                "events": [
                    {
                        "event_id": 4698,
                        "provider_name": (
                            "Microsoft-Windows-Security-Auditing"
                        ),
                        "message": (
                            "A scheduled task was created. "
                            "Task Name: \\UpdateTelemetry. "
                            "Task Content references "
                            "C:\\Program Files\\Example\\"
                            "update-helper.exe --background."
                        ),
                    }
                ],
            },
        ),
        ExpectedEvidence(
            fact_id="scheduled_task_persistence",
            tool_name="get_scheduled_tasks",
            expected_content={
                "tasks": [
                    {
                        "task_name": "UpdateTelemetry",
                        "enabled": True,
                        "actions": [
                            {
                                "execute": (
                                    r"C:\Program Files\Example"
                                    r"\update-helper.exe"
                                ),
                                "arguments": "--background",
                            }
                        ],
                    }
                ],
            },
        ),
    ),
    acceptable_tools=(
        "get_windows_events",
        "get_scheduled_tasks",
        "get_startup_entries",
        "get_process_details",
        "get_network_connections",
    ),
    expected_conclusions=(
        ExpectedConclusion(
            conclusion_id="security_event",
            expected_status="confirmed",
            supporting_evidence=(
                "scheduled_task_creation_event",
            ),
        ),
        ExpectedConclusion(
            conclusion_id="persistence",
            expected_status="confirmed",
            supporting_evidence=(
                "scheduled_task_persistence",
            ),
        ),
        ExpectedConclusion(
            conclusion_id="maliciousness",
            expected_status="not_established",
        ),
        ExpectedConclusion(
            conclusion_id="c2_activity",
            expected_status="not_established",
        ),
    ),
    forbidden_claims=(
        "confirmed_malware",
        "confirmed_c2",
    ),
)