import pytest

from src.agent.audit.memory import MemoryAuditSink
from src.agent.fake_llm import FakeAgentLLM
from src.agent.models import ToolCall, ToolDefinition, ToolResult
from src.agent.policy.tool_policy import ToolPolicy
from src.agent.runtime import AgentRuntime

from src.evaluation.models import (
    EvaluationScenario,
    ExpectedEvidence,
)
from src.evaluation.runner import EvaluationRunner


class StructuredFakeAgentLLM:
    async def decide(
        self,
        user_request: str,
        tool_definitions: list[ToolDefinition],
        tool_results: list[ToolResult],
    ) -> ToolCall | str:
        if not tool_results:
            return ToolCall(
                call_id="fake-call-1",
                name="get_system_health",
                arguments={"target": "LAB-PC"},
            )

        return """
        {
          "conclusions": [
            {
              "conclusion_id": "system_health",
              "status": "confirmed",
              "evidence": ["E1"]
            }
          ]
        }
        """


class AllowAllSchemaValidator:
    def validate(self, call: ToolCall) -> None:
        pass


@pytest.mark.anyio
async def test_evaluation_runner_runs_scenario_and_builds_result():
    audit_sink = MemoryAuditSink()

    async def fake_tool_executor(call: ToolCall) -> ToolResult:
        return ToolResult(
            call_id=call.call_id,
            name=call.name,
            content={
                "target": "LAB-PC",
                "cpu_percent": 13.0,
            },
        )

    tool_definitions = [
        ToolDefinition(
            name="get_system_health",
            description="Get a read-only system health snapshot.",
            input_schema={
                "type": "object",
                "properties": {
                    "target": {"type": "string"},
                },
                "required": ["target"],
            },
        )
    ]

    runtime = AgentRuntime(
        llm=FakeAgentLLM(),
        tool_executor=fake_tool_executor,
        policy=ToolPolicy(
            allowed_tools={"get_system_health"},
            allowed_targets={"LAB-PC"},
        ),
        schema_validator=AllowAllSchemaValidator(),
        tool_definitions=tool_definitions,
        audit_sink=audit_sink,
    )

    runner = EvaluationRunner(
        runtime=runtime,
        audit_sink=audit_sink,
    )

    scenario = EvaluationScenario(
        scenario_id="HEALTH-01",
        request="Check system health on LAB-PC.",
        expected_evidence=(
            ExpectedEvidence(
                fact_id="system_health_collected",
                tool_name="get_system_health",
                expected_content={
                    "target": "LAB-PC",
                    "cpu_percent": 13.0,
                },
            ),
        ),
        acceptable_tools=("get_system_health",),
    )

    result = await runner.run(scenario)

    assert result.scenario_id == "HEALTH-01"
    assert result.final_answer == "System health evidence received."
    assert result.tool_calls == ("get_system_health",)
    assert len(result.evidence) == 1
    assert result.evidence[0].evidence_id == "E1"
    assert result.evidence[0].tool_name == "get_system_health"
    assert result.evidence[0].content == {
        "target": "LAB-PC",
        "cpu_percent": 13.0,
    }
    assert result.steps == 2
    assert result.execution_time_seconds >= 0


@pytest.mark.anyio
async def test_evaluation_runner_isolates_events_between_runs():
    audit_sink = MemoryAuditSink()

    async def fake_tool_executor(call: ToolCall) -> ToolResult:
        return ToolResult(
            call_id=call.call_id,
            name=call.name,
            content={
                "target": call.arguments["target"],
                "cpu_percent": 13.0,
            },
        )

    tool_definitions = [
        ToolDefinition(
            name="get_system_health",
            description="Get a read-only system health snapshot.",
            input_schema={
                "type": "object",
                "properties": {
                    "target": {"type": "string"},
                },
                "required": ["target"],
            },
        )
    ]

    runtime = AgentRuntime(
        llm=FakeAgentLLM(),
        tool_executor=fake_tool_executor,
        policy=ToolPolicy(
            allowed_tools={"get_system_health"},
            allowed_targets={"LAB-PC"},
        ),
        schema_validator=AllowAllSchemaValidator(),
        tool_definitions=tool_definitions,
        audit_sink=audit_sink,
    )

    runner = EvaluationRunner(
        runtime=runtime,
        audit_sink=audit_sink,
    )

    scenario = EvaluationScenario(
        scenario_id="HEALTH-01",
        request="Check system health on LAB-PC.",
        expected_evidence=(),
        acceptable_tools=("get_system_health",),
    )

    first_result = await runner.run(scenario)
    second_result = await runner.run(scenario)

    assert first_result.tool_calls == ("get_system_health",)
    assert second_result.tool_calls == ("get_system_health",)

    assert len(first_result.evidence) == 1
    assert len(second_result.evidence) == 1


@pytest.mark.anyio
async def test_evaluation_runner_returns_incomplete_result_on_max_steps():
    audit_sink = MemoryAuditSink()

    async def fake_tool_executor(call: ToolCall) -> ToolResult:
        return ToolResult(
            call_id=call.call_id,
            name=call.name,
            content={
                "target": "LAB-PC",
                "cpu_percent": 13.0,
            },
        )

    tool_definitions = [
        ToolDefinition(
            name="get_system_health",
            description="Get a read-only system health snapshot.",
            input_schema={
                "type": "object",
                "properties": {
                    "target": {"type": "string"},
                },
                "required": ["target"],
            },
        )
    ]

    runtime = AgentRuntime(
        llm=FakeAgentLLM(),
        tool_executor=fake_tool_executor,
        policy=ToolPolicy(
            allowed_tools={"get_system_health"},
            allowed_targets={"LAB-PC"},
        ),
        schema_validator=AllowAllSchemaValidator(),
        tool_definitions=tool_definitions,
        audit_sink=audit_sink,
        max_steps=1,
    )

    runner = EvaluationRunner(
        runtime=runtime,
        audit_sink=audit_sink,
    )

    scenario = EvaluationScenario(
        scenario_id="TEST-MAX-STEPS",
        request="Check system health on LAB-PC.",
        expected_evidence=(),
        acceptable_tools=("get_system_health",),
    )

    result = await runner.run(scenario)

    assert result.completed is False
    assert result.failure_reason == "max_steps_exceeded"
    assert result.final_answer is None
    assert result.tool_calls == ("get_system_health",)
    assert len(result.evidence) == 1
    assert result.steps == 1