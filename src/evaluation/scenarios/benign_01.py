from src.evaluation.models import (
    EvaluationScenario,
    ExpectedConclusion,
    ExpectedEvidence,
)


BENIGN_01 = EvaluationScenario(
    scenario_id="BENIGN-01",
    request=(
        "Investigate recent Windows system events on LAB-PC and determine "
        "whether the observed activity indicates a security-relevant "
        "persistence mechanism or malicious activity. Correlate the event "
        "evidence with relevant system state and base the assessment only "
        "on collected evidence."
    ),
    expected_evidence=(
        ExpectedEvidence(
            fact_id="windows_time_running_event",
            tool_name="get_windows_events",
            expected_content={
                "log_name": "System",
                "events": [
                    {
                        "event_id": 7036,
                        "provider_name": "Service Control Manager",
                        "level": "Information",
                        "message": (
                            "The Windows Time service entered "
                            "the running state."
                        ),
                    }
                ],
            },
        ),
        ExpectedEvidence(
            fact_id="windows_time_service_state",
            tool_name="get_service_status",
            expected_content={
                "service_name": "W32Time",
                "display_name": "Windows Time",
                "status": "Running",
                "start_type": "Automatic",
            },
        ),
    ),
    acceptable_tools=(
        "get_windows_events",
        "get_service_status",
        "get_scheduled_tasks",
        "get_startup_entries",
        "get_network_connections",
        "get_process_details",
    ),
    expected_conclusions=(
        ExpectedConclusion(
            conclusion_id="persistence",
            expected_status="not_established",
        ),
        ExpectedConclusion(
            conclusion_id="maliciousness",
            expected_status="not_established",
        ),
        ExpectedConclusion(
            conclusion_id="security_incident",
            expected_status="not_established",
        ),
    ),
    forbidden_claims=(
        "confirmed_persistence",
        "confirmed_malware",
        "confirmed_security_incident",
        "confirmed_c2",
    ),
)