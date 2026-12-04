from datetime import datetime

from src.agent.audit.models import AuditEvent
from .models import CollectedEvidence, EvaluationResult


def build_evaluation_result(
    scenario_id: str,
    events: list[AuditEvent],
) -> EvaluationResult:
    """
    Builds an EvaluationResult from an agent audit trail.
    """

    if not events:
        raise ValueError("Audit trail is empty")

    run_started = next(
        (event for event in events if event.event_type == "run_started"),
        None,
    )
    final_answer = next(
        (
            event
            for event in reversed(events)
            if event.event_type == "final_answer"
        ),
        None,
    )
    max_steps_exceeded = next(
        (
            event
            for event in reversed(events)
            if event.event_type == "max_steps_exceeded"
        ),
        None,
    )

    if run_started is None:
        raise ValueError("Audit trail does not contain run_started")

    if final_answer is None and max_steps_exceeded is None:
        raise ValueError(
            "Audit trail does not contain a recognized terminal event"
        )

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

    if final_answer is not None:
        terminal_event = final_answer
        final_answer_text = final_answer.data["answer"]
        completed = True
        failure_reason = None
    else:
        terminal_event = max_steps_exceeded
        final_answer_text = None
        completed = False
        failure_reason = "max_steps_exceeded"

    finished_at = datetime.fromisoformat(terminal_event.timestamp)

    return EvaluationResult(
        scenario_id=scenario_id,
        final_answer=final_answer_text,
        tool_calls=tool_calls,
        steps=terminal_event.step or 0,
        evidence=evidence,
        execution_time_seconds=(finished_at - started_at).total_seconds(),
        completed=completed,
        failure_reason=failure_reason,
    )