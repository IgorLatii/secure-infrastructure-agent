import asyncio
from decouple import config

from mcp.client import Client
from openai import AsyncOpenAI

from src.agent.audit.memory import MemoryAuditSink
from src.agent.mcp_executor import MCPToolExecutor
from src.agent.policy.tool_policy import ToolPolicy
from src.agent.providers.openai import OpenAIAgentLLM
from src.agent.runtime import AgentRuntime
from src.agent.tool_registry import MCPToolRegistry
from src.agent.tool_schema_validator import ToolSchemaValidator

from src.evaluation.metrics import (
    evidence_coverage_score,
    tool_selection_score,
)
from src.evaluation.runner import EvaluationRunner
from src.evaluation.scenarios.persist_01 import PERSIST_01

from src.windows_mcp.executors.fake import FakeWindowsExecutor
from src.windows_mcp.server import create_server
from src.evaluation.models import EvaluationScenario
from src.evaluation.scenarios.health_01 import HEALTH_01
import sys

SCENARIOS = {
    "PERSIST-01": PERSIST_01,
    "HEALTH-01": HEALTH_01,
}

async def run_scenario(
    scenario: EvaluationScenario,
) -> None:
    api_key = config("OPENAI_API_KEY")

    audit_sink = MemoryAuditSink()

    mcp_server = create_server(
        executor=FakeWindowsExecutor(),
    )

    async with Client(mcp_server) as client:
        registry = MCPToolRegistry(client)
        await registry.load()

        tool_definitions = registry.get_tool_definitions()

        allowed_tools = {
            tool.name
            for tool in tool_definitions
        }

        mcp_executor = MCPToolExecutor(client)

        runtime = AgentRuntime(
            llm=OpenAIAgentLLM(
                client=AsyncOpenAI(api_key=api_key),
                model="gpt-5.6",
            ),
            tool_executor=mcp_executor.execute,
            policy=ToolPolicy(
                allowed_tools=allowed_tools,
                allowed_targets={"LAB-PC"},
            ),
            schema_validator=ToolSchemaValidator(registry),
            tool_definitions=tool_definitions,
            audit_sink=audit_sink,
            max_steps=10,
        )

        runner = EvaluationRunner(
            runtime=runtime,
            audit_sink=audit_sink,
        )

        result = await runner.run(scenario)

        selection_score = tool_selection_score(
            scenario,
            result,
        )
        coverage_score = evidence_coverage_score(
            scenario,
            result,
        )

    print()
    print(f"=== {scenario.scenario_id} EVALUATION RESULT ===")
    print(f"Scenario: {result.scenario_id}")
    print(f"Tool calls: {result.tool_calls}")
    print(f"Steps: {result.steps}")
    print(f"Execution time: {result.execution_time_seconds:.2f}s")
    print(f"Tool selection score: {selection_score:.3f}")
    print(f"Evidence coverage score: {coverage_score:.3f}")

    print()
    print("FINAL ANSWER:")
    print(result.final_answer)

    print()
    print("COLLECTED EVIDENCE:")
    for evidence in result.evidence:
        print(f"- {evidence.tool_name}: {evidence.content}")

async def main() -> None:
    if len(sys.argv) != 2:
        available = ", ".join(SCENARIOS)
        raise SystemExit(
            f"Usage: python -m scripts.run_evaluation <SCENARIO>\n"
            f"Available scenarios: {available}"
        )

    scenario_id = sys.argv[1].upper()

    try:
        scenario = SCENARIOS[scenario_id]
    except KeyError:
        available = ", ".join(SCENARIOS)
        raise SystemExit(
            f"Unknown scenario: {scenario_id}\n"
            f"Available scenarios: {available}"
        ) from None

    await run_scenario(scenario)

if __name__ == "__main__":
    asyncio.run(main())