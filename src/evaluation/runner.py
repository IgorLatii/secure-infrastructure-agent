from src.agent.audit.memory import MemoryAuditSink
from src.agent.runtime import AgentRuntime

from .models import EvaluationResult, EvaluationScenario
from .result_builder import build_evaluation_result


class EvaluationRunner:
    """
    Runs evaluation scenarios through an AgentRuntime
    and converts the audit trail into evaluation results.
    """

    def __init__(self, runtime: AgentRuntime, audit_sink: MemoryAuditSink):
        self._runtime = runtime
        self._audit_sink = audit_sink

    async def run(
        self,
        scenario: EvaluationScenario,
    ) -> EvaluationResult:
        await self._runtime.run(scenario.request)

        return build_evaluation_result(
            scenario_id=scenario.scenario_id,
            events=self._audit_sink.events,
        )