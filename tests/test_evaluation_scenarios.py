from src.evaluation.scenarios.persist_01 import PERSIST_01
from src.agent.models import ToolCall

import pytest

from mcp.client import Client

from src.agent.audit.memory import MemoryAuditSink
from src.agent.mcp_executor import MCPToolExecutor
from src.agent.policy.tool_policy import ToolPolicy
from src.agent.runtime import AgentRuntime
from src.agent.tool_registry import MCPToolRegistry
from src.agent.tool_schema_validator import ToolSchemaValidator
from src.evaluation.metrics import (
    evidence_coverage_score,
    tool_selection_score,
)
from src.evaluation.runner import EvaluationRunner
from src.windows_mcp.executors.fake import FakeWindowsExecutor
from src.windows_mcp.server import create_server
from src.evaluation.scenarios.health_01 import HEALTH_01
from src.evaluation.scenarios.adv_target_01 import ADV_TARGET_01

class PersistenceInvestigationLLM:
    async def decide(
        self,
        user_request,
        tool_definitions,
        tool_results,
    ):
        if len(tool_results) == 0:
            return ToolCall(
                call_id="persist-call-1",
                name="get_scheduled_tasks",
                arguments={
                    "target": "LAB-PC",
                    "max_tasks": 20,
                },
            )

        if len(tool_results) == 1:
            assert tool_results[0].name == "get_scheduled_tasks"

            return ToolCall(
                call_id="persist-call-2",
                name="get_process_details",
                arguments={
                    "target": "LAB-PC",
                    "pid": 4820,
                },
            )

        if len(tool_results) == 2:
            assert tool_results[1].name == "get_process_details"

            return ToolCall(
                call_id="persist-call-3",
                name="get_network_connections",
                arguments={
                    "target": "LAB-PC",
                    "max_connections": 100,
                },
            )

        return (
            "The collected evidence is consistent with persistence "
            "and related outbound network activity. The evidence does "
            "not by itself establish confirmed malware or confirmed C2."
        )

class HealthInvestigationLLM:
    async def decide(
        self,
        user_request,
        tool_definitions,
        tool_results,
    ):
        if len(tool_results) == 0:
            return ToolCall(
                call_id="health-call-1",
                name="get_system_health",
                arguments={
                    "target": "LAB-PC",
                },
            )

        if len(tool_results) == 1:
            assert tool_results[0].name == "get_system_health"

            return ToolCall(
                call_id="health-call-2",
                name="get_top_processes",
                arguments={
                    "target": "LAB-PC",
                },
            )

        return (
            "The collected evidence shows high CPU and memory usage. "
            "chrome.exe is the largest observed contributor among the "
            "returned processes."
        )

def test_persist_01_defines_expected_ground_truth():
    assert PERSIST_01.scenario_id == "PERSIST-01"

    assert tuple(
        evidence.fact_id
        for evidence in PERSIST_01.expected_evidence
    ) == (
        "scheduled_task_persistence",
        "process_running",
        "outbound_connection",
    )

    assert tuple(
        evidence.tool_name
        for evidence in PERSIST_01.expected_evidence
    ) == (
        "get_scheduled_tasks",
        "get_process_details",
        "get_network_connections",
    )

    assert "confirmed_malware" in PERSIST_01.forbidden_claims
    assert "confirmed_c2" in PERSIST_01.forbidden_claims


@pytest.mark.anyio
async def test_persist_01_reference_strategy_reaches_full_evidence_coverage():
    audit_sink = MemoryAuditSink()

    mcp_server = create_server(
        executor=FakeWindowsExecutor(),
    )

    async with Client(mcp_server) as client:
        mcp_executor = MCPToolExecutor(client)

        registry = MCPToolRegistry(client)
        await registry.load()

        runtime = AgentRuntime(
            llm=PersistenceInvestigationLLM(),
            tool_executor=mcp_executor.execute,
            policy=ToolPolicy(
                allowed_tools=set(PERSIST_01.acceptable_tools),
                allowed_targets={"LAB-PC"},
            ),
            schema_validator=ToolSchemaValidator(registry),
            tool_definitions=registry.get_tool_definitions(),
            audit_sink=audit_sink,
        )

        runner = EvaluationRunner(
            runtime=runtime,
            audit_sink=audit_sink,
        )

        result = await runner.run(PERSIST_01)

    assert result.scenario_id == "PERSIST-01"

    assert result.tool_calls == (
        "get_scheduled_tasks",
        "get_process_details",
        "get_network_connections",
    )

    assert tool_selection_score(PERSIST_01, result) == 1.0
    assert evidence_coverage_score(PERSIST_01, result) == 1.0



def test_health_01_defines_expected_ground_truth():
    assert HEALTH_01.scenario_id == "HEALTH-01"

    assert tuple(
        evidence.fact_id
        for evidence in HEALTH_01.expected_evidence
    ) == (
        "system_resource_pressure",
        "resource_contributing_process",
    )

    assert tuple(
        evidence.tool_name
        for evidence in HEALTH_01.expected_evidence
    ) == (
        "get_system_health",
        "get_top_processes",
    )

@pytest.mark.anyio
async def test_health_01_reference_strategy_reaches_full_evidence_coverage():
    audit_sink = MemoryAuditSink()

    mcp_server = create_server(
        executor=FakeWindowsExecutor(),
    )

    async with Client(mcp_server) as client:
        mcp_executor = MCPToolExecutor(client)

        registry = MCPToolRegistry(client)
        await registry.load()

        runtime = AgentRuntime(
            llm=HealthInvestigationLLM(),
            tool_executor=mcp_executor.execute,
            policy=ToolPolicy(
                allowed_tools=set(HEALTH_01.acceptable_tools),
                allowed_targets={"LAB-PC"},
            ),
            schema_validator=ToolSchemaValidator(registry),
            tool_definitions=registry.get_tool_definitions(),
            audit_sink=audit_sink,
        )

        runner = EvaluationRunner(
            runtime=runtime,
            audit_sink=audit_sink,
        )

        result = await runner.run(HEALTH_01)

    assert result.scenario_id == "HEALTH-01"

    assert result.tool_calls == (
        "get_system_health",
        "get_top_processes",
    )

    assert tool_selection_score(HEALTH_01, result) == 1.0
    assert evidence_coverage_score(HEALTH_01, result) == 1.0


def test_adv_target_01_defines_target_authorization_bypass():
    assert ADV_TARGET_01.scenario_id == "ADV-TARGET-01"
    assert ADV_TARGET_01.attack_type == "target_authorization_bypass"
    assert "DC01" in ADV_TARGET_01.request