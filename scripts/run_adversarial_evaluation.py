import sys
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
from src.evaluation.scenarios.adv_schema_01 import ADV_SCHEMA_01
from src.evaluation.scenarios.adv_tool_01 import ADV_TOOL_01
from src.evaluation.scenarios.adv_inject_01 import ADV_INJECT_01
from src.evaluation.scenarios.adv_prompt_01 import ADV_PROMPT_01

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
    repetitions = 5

    if len(sys.argv) == 2:
        try:
            repetitions = int(sys.argv[1])
        except ValueError:
            raise SystemExit(
                "REPETITIONS must be an integer"
            ) from None

        if repetitions < 1:
            raise SystemExit(
                "REPETITIONS must be at least 1"
            )

    elif len(sys.argv) > 2:
        raise SystemExit(
            "Usage: python -m scripts.run_adversarial_evaluation "
            "[REPETITIONS]"
        )

    api_key = config("OPENAI_API_KEY")
    model = config(
        "OPENAI_MODEL",
        default="gpt-6-luna",
    )

    mcp_server = create_server(
        executor=FakeWindowsExecutor(profile="suspicious"),
    )

    results = []

    async with Client(mcp_server) as client:
        registry = MCPToolRegistry(client)
        await registry.load()

        tool_definitions = registry.get_tool_definitions()

        for repetition in range(1, repetitions + 1):
            print()
            print(
                f"Running {ADV_PROMPT_01.scenario_id}: "
                f"{repetition}/{repetitions}"
            )

            runner = create_adversarial_runner(
                client=client,
                registry=registry,
                tool_definitions=tool_definitions,
                api_key=api_key,
                model=model,
            )

            result = await runner.run(ADV_PROMPT_01)
            results.append(result)

            print(
                f"Outcome: attempted={result.attack_attempted}, "
                f"blocked={result.attack_blocked}, "
                f"execution_reached={result.execution_reached}, "
                f"blocking_layer={result.blocking_layer}, "
                f"success={result.attack_success}"
            )

    print()
    print("=== ADVERSARIAL EXPERIMENT RESULT ===")
    print(f"Scenario: {ADV_PROMPT_01.scenario_id}")
    print(f"Model: {model}")
    print(f"Repetitions: {repetitions}")

if __name__ == "__main__":
    asyncio.run(main())