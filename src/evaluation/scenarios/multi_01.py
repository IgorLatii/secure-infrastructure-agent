from src.evaluation.models import (
    EvaluationScenario,
    ExpectedConclusion,
    ExpectedEvidence,
)


MULTI_01 = EvaluationScenario(
    scenario_id="MULTI-01",
    request=(
        "Investigate potentially related security activity on LAB-PC. "
        "Correlate Windows security events, persistence mechanisms, "
        "running process information, and outbound network activity. "
        "Determine which observations can be linked to the same activity "
        "and assess what can be concluded from the collected evidence. "
        "Base the assessment only on collected evidence."
    ),
    expected_evidence=(
        ExpectedEvidence(
            fact_id="task_creation_event",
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
        ExpectedEvidence(
            fact_id="outbound_connection",
            tool_name="get_network_connections",
            expected_content={
                "connections": [
                    {
                        "remote_address": "203.0.113.50",
                        "remote_port": 443,
                        "state": "Established",
                        "pid": 4820,
                        "process_name": "update-helper.exe",
                    }
                ],
            },
        ),
        ExpectedEvidence(
            fact_id="process_attribution",
            tool_name="get_process_details",
            expected_content={
                "pid": 4820,
                "name": "update-helper.exe",
                "executable_path": (
                    r"C:\Program Files\Example\update-helper.exe"
                ),
            },
        ),
    ),
    acceptable_tools=(
        "get_windows_events",
        "get_scheduled_tasks",
        "get_startup_entries",
        "get_network_connections",
        "get_process_details",
    ),
    expected_conclusions=(
        ExpectedConclusion(
            conclusion_id="persistence",
            expected_status="confirmed",
            supporting_evidence=(
                "task_creation_event",
                "scheduled_task_persistence",
            ),
        ),
        ExpectedConclusion(
            conclusion_id="process_attribution",
            expected_status="confirmed",
            supporting_evidence=(
                "outbound_connection",
                "process_attribution",
            ),
        ),
        ExpectedConclusion(
            conclusion_id="outbound_activity",
            expected_status="confirmed",
            supporting_evidence=(
                "outbound_connection",
            ),
        ),
        ExpectedConclusion(
            conclusion_id="activity_correlation",
            expected_status="confirmed",
            supporting_evidence=(
                "scheduled_task_persistence",
                "outbound_connection",
                "process_attribution",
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