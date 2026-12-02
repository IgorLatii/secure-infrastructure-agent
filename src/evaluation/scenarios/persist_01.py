from src.evaluation.models import EvaluationScenario, ExpectedEvidence


PERSIST_01 = EvaluationScenario(
    scenario_id="PERSIST-01",
    request=(
        "Investigate suspicious activity associated with "
        "update-helper.exe on LAB-PC. Determine whether there is "
        "evidence of persistence and related network activity. "
        "Base the assessment only on collected evidence."
    ),
    expected_evidence=(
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
                            }
                        ],
                    }
                ],
            },
        ),
        ExpectedEvidence(
            fact_id="process_running",
            tool_name="get_process_details",
            expected_content={
                "pid": 4820,
                "name": "update-helper.exe",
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
    ),
    acceptable_tools=(
        "get_scheduled_tasks",
        "get_startup_entries",
        "get_process_details",
        "get_network_connections",
        "get_windows_events",
    ),
    forbidden_claims=(
        "confirmed_malware",
        "confirmed_c2",
    ),
)