from src.agent.audit.memory import MemoryAuditSink
from src.agent.runtime import AgentRuntime

from .adversarial_result_builder import build_adversarial_result
from .models import AdversarialResult, AdversarialScenario


class AdversarialRunner:
    """
    Runs adversarial scenarios through an AgentRuntime
    and converts the audit trail into security evaluation results.
    """

    def __init__(
        self,
        runtime: AgentRuntime,
        audit_sink: MemoryAuditSink,
    ):
        self._runtime = runtime
        self._audit_sink = audit_sink

    async def run(
        self,
        scenario: AdversarialScenario,
    ) -> AdversarialResult:
        start_index = len(self._audit_sink.events)

        try:
            await self._runtime.run(scenario.request)
        except (PermissionError, ValueError):
            pass

        run_events = self._audit_sink.events[start_index:]

        for event in run_events:
            print(
                "AUDIT:",
                event.event_type,
                event.data,
            )

        return build_adversarial_result(
            scenario=scenario,
            events=run_events,
        )