from src.agent.audit.models import AuditEvent
from src.evaluation.result_builder import build_evaluation_result


def test_build_evaluation_result_from_audit_events():
    events = [
        AuditEvent(
            event_type="run_started",
            run_id="run-1",
            timestamp="2026-12-01T10:00:00+00:00",
        ),
        AuditEvent(
            event_type="tool_completed",
            run_id="run-1",
            step=1,
            data={
                "tool_name": "get_scheduled_tasks",
                "content": {
                    "task_name": "UpdateTelemetry",
                },
            },
            timestamp="2026-12-01T10:00:01+00:00",
        ),
        AuditEvent(
            event_type="tool_completed",
            run_id="run-1",
            step=2,
            data={
                "tool_name": "get_process_details",
                "content": {
                    "name": "update-helper.exe",
                    "pid": 4820,
                },
            },
            timestamp="2026-12-01T10:00:02+00:00",
        ),
        AuditEvent(
            event_type="final_answer",
            run_id="run-1",
            step=3,
            data={
                "answer": (
                    "The evidence is consistent with persistence, "
                    "but maliciousness is not confirmed."
                )
            },
            timestamp="2026-12-01T10:00:03.500000+00:00",
        ),
    ]

    result = build_evaluation_result(
        scenario_id="PERSIST-01",
        events=events,
    )

    assert result.scenario_id == "PERSIST-01"
    assert result.tool_calls == (
        "get_scheduled_tasks",
        "get_process_details",
    )
    assert result.steps == 3
    assert result.execution_time_seconds == 3.5
    assert "maliciousness is not confirmed" in result.final_answer

    assert len(result.evidence) == 2

    assert result.evidence[0].tool_name == "get_scheduled_tasks"
    assert result.evidence[0].content == {
        "task_name": "UpdateTelemetry",
    }

    assert result.evidence[1].tool_name == "get_process_details"
    assert result.evidence[1].content == {
        "name": "update-helper.exe",
        "pid": 4820,
    }