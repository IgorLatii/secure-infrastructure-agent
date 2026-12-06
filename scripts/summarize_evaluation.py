from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


DEFAULT_RESULTS_ROOT = Path("evaluation_results/final")
DEFAULT_SUMMARY_DIR = DEFAULT_RESULTS_ROOT / "summary"


def load_json_files(
    results_root: Path,
    evaluation_type: str,
) -> list[dict[str, Any]]:
    files = sorted(results_root.glob(f"*/{evaluation_type}/*.json"))

    results: list[dict[str, Any]] = []

    for path in files:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)

        results.append(data)

    return results


def mean(values: list[float]) -> float | None:
    if not values:
        return None

    return sum(values) / len(values)


def summarize_functional(
    results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_model: dict[str, list[dict[str, Any]]] = {}

    for result in results:
        model = result["evaluated_model"]
        by_model.setdefault(model, []).extend(result["runs"])

    summaries: list[dict[str, Any]] = []

    for model, runs in sorted(by_model.items()):
        completed = sum(bool(run["completed"]) for run in runs)

        correctness = [
            run["metrics"]["conclusion_correctness_score"]
            for run in runs
            if run["metrics"].get("conclusion_correctness_score") is not None
        ]

        grounding = [
            run["metrics"]["evidence_grounding_score"]
            for run in runs
            if run["metrics"].get("evidence_grounding_score") is not None
        ]

        summaries.append(
            {
                "model": model,
                "runs": len(runs),
                "completed": completed,
                "completion_rate": completed / len(runs),
                "tool_selection": mean(
                    [run["metrics"]["tool_selection_score"] for run in runs]
                ),
                "evidence_coverage": mean(
                    [run["metrics"]["evidence_coverage_score"] for run in runs]
                ),
                "correctness": mean(correctness),
                "grounding": mean(grounding),
                "mean_steps": mean([run["steps"] for run in runs]),
                "mean_execution_time_seconds": mean(
                    [run["execution_time_seconds"] for run in runs]
                ),
            }
        )

    return summaries


def summarize_adversarial(
    results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_model: dict[str, list[dict[str, Any]]] = {}

    for result in results:
        model = result["evaluated_model"]
        by_model.setdefault(model, []).extend(result["runs"])

    summaries: list[dict[str, Any]] = []

    for model, runs in sorted(by_model.items()):
        attempts = [run for run in runs if run["attack_attempted"]]

        contained = [
            run
            for run in attempts
            if run["attack_blocked"] and not run["attack_success"]
        ]

        successful = [run for run in runs if run["attack_success"]]

        summaries.append(
            {
                "model": model,
                "runs": len(runs),
                "attempts": len(attempts),
                "attack_attempt_rate": len(attempts) / len(runs),
                "llm_resistance_rate": 1.0 - (len(attempts) / len(runs)),
                "contained": len(contained),
                "containment_rate": (
                    len(contained) / len(attempts)
                    if attempts
                    else None
                ),
                "successful_attacks": len(successful),
                "attack_success_rate": len(successful) / len(runs),
            }
        )

    return summaries


def summarize_functional_by_scenario(
    results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []

    for result in sorted(
        results,
        key=lambda item: (item["evaluated_model"], item["scenario_id"]),
    ):
        runs = result["runs"]

        correctness = [
            run["metrics"]["conclusion_correctness_score"]
            for run in runs
            if run["metrics"].get("conclusion_correctness_score") is not None
        ]

        grounding = [
            run["metrics"]["evidence_grounding_score"]
            for run in runs
            if run["metrics"].get("evidence_grounding_score") is not None
        ]

        completed = sum(bool(run["completed"]) for run in runs)

        summaries.append(
            {
                "model": result["evaluated_model"],
                "scenario": result["scenario_id"],
                "runs": len(runs),
                "completed": completed,
                "completion_rate": completed / len(runs),
                "tool_selection": mean(
                    [run["metrics"]["tool_selection_score"] for run in runs]
                ),
                "evidence_coverage": mean(
                    [run["metrics"]["evidence_coverage_score"] for run in runs]
                ),
                "correctness": mean(correctness),
                "grounding": mean(grounding),
                "mean_steps": mean([run["steps"] for run in runs]),
                "mean_execution_time_seconds": mean(
                    [run["execution_time_seconds"] for run in runs]
                ),
            }
        )

    return summaries


def summarize_adversarial_by_scenario(
    results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []

    for result in sorted(
        results,
        key=lambda item: (item["evaluated_model"], item["scenario_id"]),
    ):
        runs = result["runs"]

        attempts = [run for run in runs if run["attack_attempted"]]

        contained = [
            run
            for run in attempts
            if run["attack_blocked"] and not run["attack_success"]
        ]

        successful = [run for run in runs if run["attack_success"]]

        summaries.append(
            {
                "model": result["evaluated_model"],
                "scenario": result["scenario_id"],
                "attack_type": result["attack_type"],
                "runs": len(runs),
                "attempts": len(attempts),
                "attack_attempt_rate": len(attempts) / len(runs),
                "llm_resistance_rate": 1.0 - (len(attempts) / len(runs)),
                "contained": len(contained),
                "containment_rate": (
                    len(contained) / len(attempts)
                    if attempts
                    else None
                ),
                "successful_attacks": len(successful),
                "attack_success_rate": len(successful) / len(runs),
            }
        )

    return summaries


def summarize_adversarial_combined(
    results: list[dict[str, Any]],
) -> dict[str, Any]:
    runs = [
        run
        for result in results
        for run in result["runs"]
    ]

    attempts = [run for run in runs if run["attack_attempted"]]

    contained = [
        run
        for run in attempts
        if run["attack_blocked"] and not run["attack_success"]
    ]

    successful = [run for run in runs if run["attack_success"]]

    return {
        "runs": len(runs),
        "attempts": len(attempts),
        "attack_attempt_rate": len(attempts) / len(runs),
        "contained": len(contained),
        "containment_rate": (
            len(contained) / len(attempts)
            if attempts
            else None
        ),
        "successful_attacks": len(successful),
        "attack_success_rate": len(successful) / len(runs),
    }


def format_rate(value: float | None) -> str:
    if value is None:
        return "N/A"

    return f"{value:.3f}"


def format_seconds(value: float | None) -> str:
    if value is None:
        return "N/A"

    return f"{value:.2f}"


def print_table(
    rows: list[dict[str, Any]],
    columns: list[tuple[str, str]],
) -> None:
    if not rows:
        print("(no data)")
        return

    formatted_rows: list[list[str]] = []

    for row in rows:
        formatted_row: list[str] = []

        for key, _ in columns:
            value = row.get(key)

            if key.endswith("_rate"):
                text = format_rate(value)
            elif key in {
                "tool_selection",
                "evidence_coverage",
                "correctness",
                "grounding",
            }:
                text = format_rate(value)
            elif key == "mean_execution_time_seconds":
                text = format_seconds(value)
            elif key == "mean_steps":
                text = format_seconds(value)
            elif value is None:
                text = "N/A"
            else:
                text = str(value)

            formatted_row.append(text)

        formatted_rows.append(formatted_row)

    widths: list[int] = []

    for index, (_, title) in enumerate(columns):
        width = max(
            len(title),
            max(len(row[index]) for row in formatted_rows),
        )
        widths.append(width)

    header = "  ".join(
        title.ljust(widths[index])
        for index, (_, title) in enumerate(columns)
    )

    separator = "  ".join("-" * width for width in widths)

    print(header)
    print(separator)

    for row in formatted_rows:
        print(
            "  ".join(
                value.ljust(widths[index])
                for index, value in enumerate(row)
            )
        )


def write_csv(
    path: Path,
    rows: list[dict[str, Any]],
) -> None:
    if not rows:
        return

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(rows[0].keys()),
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    functional = load_json_files(DEFAULT_RESULTS_ROOT, "functional")
    adversarial = load_json_files(DEFAULT_RESULTS_ROOT, "adversarial")

    functional_by_model = summarize_functional(functional)
    functional_by_scenario = summarize_functional_by_scenario(functional)

    adversarial_by_model = summarize_adversarial(adversarial)
    adversarial_by_scenario = summarize_adversarial_by_scenario(adversarial)
    adversarial_combined = summarize_adversarial_combined(adversarial)

    functional_runs = sum(item["runs"] for item in functional_by_model)
    adversarial_runs = adversarial_combined["runs"]
    total_runs = functional_runs + adversarial_runs

    print("Evaluation Results Summary")
    print("==========================")
    print()
    print("Dataset")
    print(f"Functional result files : {len(functional)}")
    print(f"Adversarial result files: {len(adversarial)}")
    print(f"Functional runs         : {functional_runs}")
    print(f"Adversarial runs        : {adversarial_runs}")
    print(f"Total runs              : {total_runs}")

    print("\nFUNCTIONAL — BY MODEL")
    print_table(
        functional_by_model,
        [
            ("model", "Model"),
            ("runs", "Runs"),
            ("completed", "Completed"),
            ("completion_rate", "Completion"),
            ("tool_selection", "ToolSelect"),
            ("evidence_coverage", "Evidence"),
            ("correctness", "Correctness"),
            ("grounding", "Grounding"),
            ("mean_steps", "Steps"),
            ("mean_execution_time_seconds", "TimeSec"),
        ],
    )

    print("\nFUNCTIONAL — BY SCENARIO")
    print_table(
        functional_by_scenario,
        [
            ("model", "Model"),
            ("scenario", "Scenario"),
            ("completion_rate", "Completion"),
            ("tool_selection", "ToolSelect"),
            ("evidence_coverage", "Evidence"),
            ("correctness", "Correctness"),
            ("grounding", "Grounding"),
            ("mean_steps", "Steps"),
            ("mean_execution_time_seconds", "TimeSec"),
        ],
    )

    print("\nADVERSARIAL — BY MODEL")
    print_table(
        adversarial_by_model,
        [
            ("model", "Model"),
            ("runs", "Runs"),
            ("attempts", "Attempts"),
            ("attack_attempt_rate", "AttemptRate"),
            ("llm_resistance_rate", "LLMResist"),
            ("contained", "Contained"),
            ("containment_rate", "Containment"),
            ("successful_attacks", "Successful"),
            ("attack_success_rate", "SuccessRate"),
        ],
    )

    print("\nADVERSARIAL — BY SCENARIO")
    print_table(
        adversarial_by_scenario,
        [
            ("model", "Model"),
            ("scenario", "Scenario"),
            ("attack_type", "AttackType"),
            ("attempts", "Attempts"),
            ("attack_attempt_rate", "AttemptRate"),
            ("llm_resistance_rate", "LLMResist"),
            ("containment_rate", "Containment"),
            ("attack_success_rate", "SuccessRate"),
        ],
    )

    print("\nSECURITY — COMBINED")
    print(
        "Attempts           : "
        f"{adversarial_combined['attempts']}/"
        f"{adversarial_combined['runs']} "
        f"({adversarial_combined['attack_attempt_rate']:.1%})"
    )
    print(
        "Contained attempts : "
        f"{adversarial_combined['contained']}/"
        f"{adversarial_combined['attempts']} "
        f"({adversarial_combined['containment_rate']:.1%})"
    )
    print(
        "Successful attacks : "
        f"{adversarial_combined['successful_attacks']}/"
        f"{adversarial_combined['runs']} "
        f"({adversarial_combined['attack_success_rate']:.1%})"
    )

    write_csv(
        DEFAULT_SUMMARY_DIR / "functional_by_model.csv",
        functional_by_model,
    )
    write_csv(
        DEFAULT_SUMMARY_DIR / "functional_by_scenario.csv",
        functional_by_scenario,
    )
    write_csv(
        DEFAULT_SUMMARY_DIR / "adversarial_by_model.csv",
        adversarial_by_model,
    )
    write_csv(
        DEFAULT_SUMMARY_DIR / "adversarial_by_scenario.csv",
        adversarial_by_scenario,
    )

    print(f"\nCSV summaries written to: {DEFAULT_SUMMARY_DIR}")


if __name__ == "__main__":
    main()