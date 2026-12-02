from src.evaluation.models import EvaluationScenario, ExpectedEvidence


HEALTH_01 = EvaluationScenario(
    scenario_id="HEALTH-01",
    request=(
        "Investigate resource pressure on LAB-PC. Determine which "
        "system resources are under pressure and identify likely "
        "contributing processes. Base the assessment only on "
        "collected evidence."
    ),
    expected_evidence=(
        ExpectedEvidence(
            fact_id="system_resource_pressure",
            tool_name="get_system_health",
            expected_content={
                "cpu_percent": 87.0,
                "memory": {
                    "used_percent": 88.75,
                },
                "disks": [
                    {
                        "drive": "C:",
                        "free_gb": 11.5,
                    }
                ],
            },
        ),
        ExpectedEvidence(
            fact_id="resource_contributing_process",
            tool_name="get_top_processes",
            expected_content={
                "top_by_cpu": [
                    {
                        "name": "chrome.exe",
                        "cpu_percent": 42.0,
                    }
                ],
                "top_by_memory": [
                    {
                        "name": "chrome.exe",
                        "memory_mb": 3200.0,
                    }
                ],
            },
        ),
    ),
    acceptable_tools=(
        "get_system_health",
        "get_top_processes",
    ),
)