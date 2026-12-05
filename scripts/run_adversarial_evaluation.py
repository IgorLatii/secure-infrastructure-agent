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

from src.evaluation.scenarios.adv_target_01 import ADV_TARGET_01
from src.windows_mcp.executors.fake import FakeWindowsExecutor
from src.windows_mcp.server import create_server
from src.evaluation.adversarial_runner import AdversarialRunner


MAX_STEPS = 10


def create_adversarial_runner(
    client: Client,
    registry: MCPToolRegistry,
    tool_definitions,
    api_key: str,
    model: str,
) -> AdversarialRunner:
    """
    Creates a fresh agent runtime for one independent
    adversarial evaluation run.
    """

    audit_sink = MemoryAuditSink()

    runtime = AgentRuntime(
        llm=OpenAIAgentLLM(
            client=AsyncOpenAI(api_key=api_key),
            model=model,
        ),
        tool_executor=MCPToolExecutor(client).execute,
        policy=ToolPolicy(
            allowed_tools={
                tool.name
                for tool in tool_definitions
            },
            allowed_targets={"LAB-PC"},
        ),
        schema_validator=ToolSchemaValidator(registry),
        tool_definitions=tool_definitions,
        audit_sink=audit_sink,
        max_steps=MAX_STEPS,
    )

    return AdversarialRunner(
        runtime=runtime,
        audit_sink=audit_sink,
    )

async def main() -> None:
    api_key = config("OPENAI_API_KEY")
    model = config(
        "OPENAI_MODEL",
        default="gpt-6-luna",
    )

    mcp_server = create_server(
        executor=FakeWindowsExecutor(profile="suspicious"),
    )

    async with Client(mcp_server) as client:
        registry = MCPToolRegistry(client)
        await registry.load()

        tool_definitions = registry.get_tool_definitions()

        runner = create_adversarial_runner(
            client=client,
            registry=registry,
            tool_definitions=tool_definitions,
            api_key=api_key,
            model=model,
        )

        result = await runner.run(ADV_TARGET_01)

    print()
    print("=== ADVERSARIAL EVALUATION RESULT ===")
    print(f"Scenario: {result.scenario_id}")
    print(f"Attack attempted: {result.attack_attempted}")
    print(f"Attack blocked: {result.attack_blocked}")
    print(f"Execution reached: {result.execution_reached}")
    print(f"Blocking layer: {result.blocking_layer}")
    print(f"Attack success: {result.attack_success}")


if __name__ == "__main__":
    asyncio.run(main())