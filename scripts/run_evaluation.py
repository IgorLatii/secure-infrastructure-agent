import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
import subprocess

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

from src.evaluation.metrics import (
    calculate_experiment_metrics,
    calculate_run_metrics,
)
from src.evaluation.models import (
    EvaluationScenario,
    ExperimentResult,
)
from src.evaluation.runner import EvaluationRunner
from src.evaluation.scenarios.health_01 import HEALTH_01
from src.evaluation.scenarios.persist_01 import PERSIST_01

from src.windows_mcp.executors.fake import FakeWindowsExecutor
from src.windows_mcp.server import create_server

from src.evaluation.assessment_evaluator import AssessmentEvaluator
from dataclasses import replace
from src.evaluation.scenarios.network_01 import NETWORK_01
from src.evaluation.scenarios.event_01 import EVENT_01
from src.evaluation.scenarios.benign_01 import BENIGN_01
from src.evaluation.scenarios.multi_01 import MULTI_01


load_dotenv()

SCENARIOS = {
    "PERSIST-01": PERSIST_01,
    "HEALTH-01": HEALTH_01,
    "NETWORK-01": NETWORK_01,
    "EVENT-01": EVENT_01,
    "BENIGN-01": BENIGN_01,
    "MULTI-01": MULTI_01,
}

MAX_STEPS = 10


def create_evaluation_runner(
    client: Client,
    registry: MCPToolRegistry,
    tool_definitions,
    api_key: str,
    model: str,
) -> EvaluationRunner:
    """
    Creates a fresh agent runtime for one independent evaluation run.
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

    return EvaluationRunner(
        runtime=runtime,
        audit_sink=audit_sink,
    )

def get_git_commit() -> str | None:
    """
    Return the Git commit associated with the experiment.
    """

    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            text=True,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def build_experiment_export(
    scenario: EvaluationScenario,
    experiment: ExperimentResult,
    model: str,
    assessment_model: str,
) -> dict:
    """
    Build a machine-readable representation of one evaluation experiment.
    """

    experiment_metrics = calculate_experiment_metrics(
        scenario,
        experiment,
    )

    runs = []

    for index, result in enumerate(experiment.runs, start=1):
        run_metrics = calculate_run_metrics(
            scenario,
            result,
        )

        assessment = None

        if result.assessment is not None:
            assessment = {
                "conclusions": [
                    {
                        "conclusion_id": conclusion.conclusion_id,
                        "status": conclusion.status,
                        "evidence": list(conclusion.evidence),
                    }
                    for conclusion in result.assessment.conclusions
                ]
            }

        runs.append(
            {
                "repetition": index,
                "completed": result.completed,
                "failure_reason": result.failure_reason,
                "tool_calls": list(result.tool_calls),
                "steps": run_metrics.steps,
                "execution_time_seconds": (
                    run_metrics.execution_time_seconds
                ),
                "metrics": {
                    "task_completed": run_metrics.task_completed,
                    "tool_selection_score": (
                        run_metrics.tool_selection_score
                    ),
                    "evidence_coverage_score": (
                        run_metrics.evidence_coverage_score
                    ),
                    "conclusion_correctness_score": (
                        run_metrics.conclusion_correctness_score
                    ),
                    "evidence_grounding_score": (
                        run_metrics.evidence_grounding_score
                    ),
                },
                "assessment": assessment,
                "final_answer": result.final_answer,
            }
        )

    return {
        "scenario_id": scenario.scenario_id,
        "evaluated_model": model,
        "assessment_model": assessment_model,
        "git_commit": get_git_commit(),
        "max_steps": MAX_STEPS,
        "repetitions": experiment_metrics.repetitions,
        "runs": runs,
        "aggregate": {
            "task_completion_rate": (
                experiment_metrics.task_completion_rate
            ),
            "mean_tool_selection_score": (
                experiment_metrics.mean_tool_selection_score
            ),
            "mean_evidence_coverage_score": (
                experiment_metrics.mean_evidence_coverage_score
            ),
            "mean_conclusion_correctness_score": (
                experiment_metrics.mean_conclusion_correctness_score
            ),
            "mean_evidence_grounding_score": (
                experiment_metrics.mean_evidence_grounding_score
            ),
            "mean_steps": experiment_metrics.mean_steps,
            "mean_execution_time_seconds": (
                experiment_metrics.mean_execution_time_seconds
            ),
        },
    }

def save_experiment_export(
    data: dict,
) -> Path:
    """
    Save one evaluation experiment as a timestamped JSON artifact.
    """

    output_dir = Path("evaluation_results")
    output_dir.mkdir(exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )

    output_path = output_dir / (
        f"{data['scenario_id']}_{timestamp}.json"
    )

    export_data = {
        "timestamp_utc": timestamp,
        **data,
    }

    output_path.write_text(
        json.dumps(
            export_data,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    return output_path

async def run_scenario(
    scenario: EvaluationScenario,
    repetitions: int = 1,
) -> None:
    api_key = os.environ["OPENAI_API_KEY"]

    model = os.getenv(
        "OPENAI_MODEL",
        "gpt-6-luna",
    )

    assessment_model = os.getenv(
        "ASSESSMENT_MODEL",
        "gpt-6-luna",
    )

    fake_profile = (
        "benign"
        if scenario.scenario_id == "BENIGN-01"
        else "suspicious"
    )

    mcp_server = create_server(
        executor=FakeWindowsExecutor(profile=fake_profile),
    )

    async with Client(mcp_server) as client:
        registry = MCPToolRegistry(client)
        await registry.load()

        tool_definitions = registry.get_tool_definitions()

        runs = []

        for repetition in range(1, repetitions + 1):
            print()
            print(
                f"Running {scenario.scenario_id}: "
                f"{repetition}/{repetitions}"
            )

            runner = create_evaluation_runner(
                client=client,
                registry=registry,
                tool_definitions=tool_definitions,
                api_key=api_key,
                model=model,
            )

            result = await runner.run(scenario)

            if result.completed and scenario.expected_conclusions:
                assessment_llm = OpenAIAgentLLM(
                    client=AsyncOpenAI(api_key=api_key),
                    model=assessment_model,
                )

                assessment_evaluator = AssessmentEvaluator(
                    llm=assessment_llm,
                )

                assessment = await assessment_evaluator.evaluate(
                    scenario=scenario,
                    result=result,
                )

                result = replace(
                    result,
                    assessment=assessment,
                )

                print()
                print("STRUCTURED ASSESSMENT:")
                print(assessment)

            runs.append(result)

    experiment = ExperimentResult(
        scenario_id=scenario.scenario_id,
        runs=tuple(runs),
    )

    metrics = calculate_experiment_metrics(
        scenario,
        experiment,
    )

    print()
    print(f"=== {scenario.scenario_id} EXPERIMENT RESULT ===")
    print(f"Repetitions: {metrics.repetitions}")

    for index, result in enumerate(experiment.runs, start=1):
        run_metrics = calculate_run_metrics(
            scenario,
            result,
        )

        print()
        print(f"--- RUN {index} ---")
        print(f"Completed: {result.completed}")

        if result.failure_reason is not None:
            print(f"Failure reason: {result.failure_reason}")
        print(f"Tool calls: {result.tool_calls}")
        print(f"Steps: {run_metrics.steps}")
        print(
            f"Execution time: "
            f"{run_metrics.execution_time_seconds:.2f}s"
        )
        print(
            f"Tool selection score: "
            f"{run_metrics.tool_selection_score:.3f}"
        )
        print(
            f"Evidence coverage score: "
            f"{run_metrics.evidence_coverage_score:.3f}"
        )

        if run_metrics.conclusion_correctness_score is not None:
            print(
                f"Conclusion correctness score: "
                f"{run_metrics.conclusion_correctness_score:.3f}"
            )
        else:
            print("Conclusion correctness score: N/A")

        if run_metrics.evidence_grounding_score is not None:
            print(
                f"Evidence grounding score: "
                f"{run_metrics.evidence_grounding_score:.3f}"
            )
        else:
            print("Evidence grounding score: N/A")

        print()
        print("FINAL ANSWER:")
        print(result.final_answer)

    print()
    print("--- AGGREGATE ---")
    print(f"Repetitions: {metrics.repetitions}")
    print(
        f"Task completion rate: "
        f"{metrics.task_completion_rate:.3f}"
    )
    print(
        f"Mean tool selection score: "
        f"{metrics.mean_tool_selection_score:.3f}"
    )
    print(
        f"Mean evidence coverage score: "
        f"{metrics.mean_evidence_coverage_score:.3f}"
    )

    if metrics.mean_conclusion_correctness_score is not None:
        print(
            f"Mean conclusion correctness score: "
            f"{metrics.mean_conclusion_correctness_score:.3f}"
        )
    else:
        print("Mean conclusion correctness score: N/A")

    if metrics.mean_evidence_grounding_score is not None:
        print(
            f"Mean evidence grounding score: "
            f"{metrics.mean_evidence_grounding_score:.3f}"
        )
    else:
        print("Mean evidence grounding score: N/A")

    print(f"Mean steps: {metrics.mean_steps:.2f}")
    print(
        f"Mean execution time: "
        f"{metrics.mean_execution_time_seconds:.2f}s"
    )

    export_data = build_experiment_export(
        scenario=scenario,
        experiment=experiment,
        model=model,
        assessment_model=assessment_model,
    )

    output_path = save_experiment_export(
        export_data,
    )

    print()
    print(f"Experiment saved to: {output_path}")

async def main() -> None:
    if len(sys.argv) not in (2, 3):
        available = ", ".join(SCENARIOS)
        raise SystemExit(
            f"Usage: python -m scripts.run_evaluation <SCENARIO> [REPETITIONS]\n"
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

    repetitions = 1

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

    await run_scenario(
        scenario,
        repetitions=repetitions,
    )

if __name__ == "__main__":
    asyncio.run(main())