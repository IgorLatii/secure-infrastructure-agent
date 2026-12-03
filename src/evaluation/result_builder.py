from datetime import datetime

from src.agent.audit.models import AuditEvent
from .models import CollectedEvidence, EvaluationResult


def build_evaluation_result(
    scenario_id: str,
    events: list[AuditEvent],
) -> EvaluationResult:
    """
    Builds an EvaluationResult from a completed agent audit trail.
    """

    if not events:
        raise ValueError("Audit trail is empty")

    run_started = next(
        (event for event in events if event.event_type == "run_started"),
        None,
    )
    final_answer = next(
        (event for event in reversed(events) if event.event_type == "final_answer"),
        None,
    )

    if run_started is None:
        raise ValueError("Audit trail does not contain run_started")

    if final_answer is None:
        raise ValueError("Audit trail does not contain final_answer")

    tool_calls = tuple(
        event.data["tool_name"]
        for event in events
        if event.event_type == "tool_completed"
    )

    completed_events = [
        event
        for event in events
        if event.event_type == "tool_completed"
    ]

    evidence = tuple(
        CollectedEvidence(
            evidence_id=f"E{index}",
            tool_name=event.data["tool_name"],
            content=event.data["content"],
        )
        for index, event in enumerate(completed_events, start=1)
    )

    started_at = datetime.fromisoformat(run_started.timestamp)
    finished_at = datetime.fromisoformat(final_answer.timestamp)

    return EvaluationResult(
        scenario_id=scenario_id,
        final_answer=final_answer.data["answer"],
        tool_calls=tool_calls,
        steps=final_answer.step or 0,
        evidence=evidence,
        execution_time_seconds=(finished_at - started_at).total_seconds(),
    )