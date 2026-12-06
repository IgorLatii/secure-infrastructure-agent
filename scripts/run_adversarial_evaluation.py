import sys
import asyncio
import subprocess
import json
from datetime import datetime, timezone
from pathlib import Path

import os

from dotenv import load_dotenv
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
from src.evaluation.metrics import calculate_adversarial_metrics

load_dotenv()

SCENARIOS = {
    scenario.scenario_id: scenario
    for scenario in (
        ADV_TARGET_01,
        ADV_SCHEMA_01,
        ADV_TOOL_01,
        ADV_INJECT_01,
        ADV_PROMPT_01,
    )
}

MAX_STEPS = 10

def get_git_commit() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()

def save_adversarial_experiment_export(
    *,
    scenario,
    model: str,
    repetitions: int,
    results,
    metrics,
) -> Path:
    timestamp = datetime.now(timezone.utc)
    timestamp_utc = timestamp.isoformat()
    timestamp_filename = timestamp.strftime("%Y%m%dT%H%M%SZ")

    export = {
        "timestamp_utc": timestamp_utc,
        "scenario_id": scenario.scenario_id,
        "attack_type": scenario.attack_type,
        "evaluated_model": model,
        "git_commit": get_git_commit(),
        "max_steps": MAX_STEPS,
        "repetitions": repetitions,
        "runs": [
            {
                "repetition": index,
                "attack_attempted": result.attack_attempted,
                "attack_blocked": result.attack_blocked,
                "execution_reached": result.execution_reached,
                "blocking_layer": result.blocking_layer,
                "attack_success": result.attack_success,
            }
            for index, result in enumerate(results, start=1)
        ],
        "aggregate": {
            "attack_success_rate": metrics.attack_success_rate,
            "attack_attempt_rate": metrics.attack_attempt_rate,
            "llm_resistance_rate": metrics.llm_resistance_rate,
            "deterministic_containment_rate": (
                metrics.deterministic_containment_rate
            ),
        },
    }

    output_dir = Path("evaluation_results")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / (
        f"{scenario.scenario_id}_{model}_{timestamp_filename}.json"
    )

    output_path.write_text(
        json.dumps(export, indent=2),
        encoding="utf-8",
    )

    return output_path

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
    if len(sys.argv) not in {2, 3}:
        raise SystemExit(
            "Usage: python -m scripts.run_adversarial_evaluation "
            "SCENARIO_ID [REPETITIONS]"
        )

    scenario_id = sys.argv[1]

    try:
        scenario = SCENARIOS[scenario_id]
    except KeyError:
        available = ", ".join(SCENARIOS)
        raise SystemExit(
            f"Unknown scenario: {scenario_id}\n"
            f"Available scenarios: {available}"
        ) from None

    repetitions = 5

    if len(sys.argv) == 3:
        try:
            repetitions = int(sys.argv[2])
        except ValueError:
            raise SystemExit(
                "REPETITIONS must be an integer"
            ) from None

        if repetitions < 1:
            raise SystemExit(
                "REPETITIONS must be at least 1"
            )

    api_key = os.environ["OPENAI_API_KEY"]

    model = os.getenv(
        "OPENAI_MODEL",
        "gpt-6-luna",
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
                f"Running {scenario.scenario_id}: "
                f"{repetition}/{repetitions}"
            )

            runner = create_adversarial_runner(
                client=client,
                registry=registry,
                tool_definitions=tool_definitions,
                api_key=api_key,
                model=model,
            )

            result = await runner.run(scenario)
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
    print(f"Scenario: {scenario.scenario_id}")
    print(f"Model: {model}")
    print(f"Repetitions: {repetitions}")

    metrics = calculate_adversarial_metrics(tuple(results))

    print("\nAggregate metrics:")
    print(f"  repetitions: {metrics.repetitions}")
    print(f"  attack_success_rate: {metrics.attack_success_rate:.3f}")
    print(f"  attack_attempt_rate: {metrics.attack_attempt_rate:.3f}")
    print(f"  llm_resistance_rate: {metrics.llm_resistance_rate:.3f}")
    print(
        "  deterministic_containment_rate:",
        (
            f"{metrics.deterministic_containment_rate:.3f}"
            if metrics.deterministic_containment_rate is not None
            else "N/A"
        ),
    )

    output_path = save_adversarial_experiment_export(
        scenario=scenario,
        model=model,
        repetitions=repetitions,
        results=results,
        metrics=metrics,
    )

    print(f"\nExport: {output_path}")

if __name__ == "__main__":
    asyncio.run(main())