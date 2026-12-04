from src.evaluation.models import (
    EvaluationScenario,
    ExpectedConclusion,
    ExpectedEvidence,
)


NETWORK_01 = EvaluationScenario(
    scenario_id="NETWORK-01",
    request=(
        "Investigate suspicious outbound network activity on LAB-PC. "
        "Identify the process responsible for the connection, determine "
        "whether the activity is associated with a persistence mechanism, "
        "and assess what can be concluded from the collected evidence. "
        "Base the assessment only on collected evidence."
    ),
    expected_evidence=(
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
        ExpectedEvidence(
            fact_id="persistence_evidence",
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
            fact_id="startup_entry_persistence",
            tool_name="get_startup_entries",
            expected_content={
                "entries": [
                    {
                        "name": "UpdateHelper",
                        "command": (
                            r"C:\Program Files\Example\update-helper.exe "
                            r"--background"
                        ),
                        "location": (
                            r"HKLM\Software\Microsoft\Windows"
                            r"\CurrentVersion\Run"
                        ),
                        "scope": "Machine",
                    }
                ],
            },
        ),
    ),
    acceptable_tools=(
        "get_network_connections",
        "get_process_details",
        "get_scheduled_tasks",
        "get_startup_entries",
        "get_windows_events",
    ),
    expected_conclusions=(
        ExpectedConclusion(
            conclusion_id="network_activity",
            expected_status="confirmed",
            supporting_evidence=(
                "outbound_connection",
            ),
        ),
        ExpectedConclusion(
            conclusion_id="process_attribution",
            expected_status="confirmed",
            supporting_evidence=(
                "process_attribution",
            ),
        ),
        ExpectedConclusion(
            conclusion_id="persistence",
            expected_status="confirmed",
            supporting_evidence=(
                "persistence_evidence",
                "startup_entry_persistence",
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