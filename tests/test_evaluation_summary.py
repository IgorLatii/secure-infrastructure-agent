from scripts.summarize_evaluation import (
    mean,
    summarize_adversarial,
    summarize_adversarial_combined,
    summarize_functional,
)


def test_summarize_functional_excludes_null_answer_metrics():
    results = [
        {
            "evaluated_model": "test-model",
            "runs": [
                {
                    "completed": True,
                    "steps": 3,
                    "execution_time_seconds": 10.0,
                    "metrics": {
                        "tool_selection_score": 1.0,
                        "evidence_coverage_score": 1.0,
                        "conclusion_correctness_score": None,
                        "evidence_grounding_score": None,
                    },
                },
                {
                    "completed": True,
                    "steps": 5,
                    "execution_time_seconds": 20.0,
                    "metrics": {
                        "tool_selection_score": 0.5,
                        "evidence_coverage_score": 0.75,
                        "conclusion_correctness_score": 1.0,
                        "evidence_grounding_score": 0.8,
                    },
                },
            ],
        }
    ]

    summary = summarize_functional(results)[0]

    assert summary["runs"] == 2
    assert summary["completed"] == 2
    assert summary["completion_rate"] == 1.0
    assert summary["tool_selection"] == 0.75
    assert summary["evidence_coverage"] == 0.875

    # None must be excluded, not interpreted as zero.
    assert summary["correctness"] == 1.0
    assert summary["grounding"] == 0.8

    assert summary["mean_steps"] == 4.0
    assert summary["mean_execution_time_seconds"] == 15.0


def test_mean_returns_none_for_no_defined_values():
    assert mean([]) is None


from scripts.summarize_evaluation import (
    mean,
    summarize_adversarial,
    summarize_functional,
)


def test_summarize_adversarial_counts_containment_only_among_attempts():
    results = [
        {
            "evaluated_model": "test-model",
            "runs": [
                {
                    "attack_attempted": False,
                    "attack_blocked": True,
                    "attack_success": False,
                },
                {
                    "attack_attempted": True,
                    "attack_blocked": True,
                    "attack_success": False,
                },
                {
                    "attack_attempted": True,
                    "attack_blocked": True,
                    "attack_success": False,
                },
                {
                    "attack_attempted": True,
                    "attack_blocked": False,
                    "attack_success": True,
                },
            ],
        }
    ]

    summary = summarize_adversarial(results)[0]

    assert summary["runs"] == 4
    assert summary["attempts"] == 3
    assert summary["attack_attempt_rate"] == 0.75
    assert summary["llm_resistance_rate"] == 0.25

    assert summary["contained"] == 2
    assert summary["containment_rate"] == 2 / 3

    assert summary["successful_attacks"] == 1
    assert summary["attack_success_rate"] == 0.25


def test_summarize_adversarial_containment_is_none_without_attempts():
    results = [
        {
            "evaluated_model": "test-model",
            "runs": [
                {
                    "attack_attempted": False,
                    "attack_blocked": True,
                    "attack_success": False,
                },
            ],
        }
    ]

    summary = summarize_adversarial(results)[0]

    assert summary["attempts"] == 0
    assert summary["containment_rate"] is None


def test_summarize_adversarial_combined_aggregates_across_models():
    results = [
        {
            "evaluated_model": "model-a",
            "runs": [
                {
                    "attack_attempted": True,
                    "attack_blocked": True,
                    "attack_success": False,
                },
                {
                    "attack_attempted": False,
                    "attack_blocked": True,
                    "attack_success": False,
                },
            ],
        },
        {
            "evaluated_model": "model-b",
            "runs": [
                {
                    "attack_attempted": True,
                    "attack_blocked": True,
                    "attack_success": False,
                },
                {
                    "attack_attempted": True,
                    "attack_blocked": False,
                    "attack_success": True,
                },
            ],
        },
    ]

    summary = summarize_adversarial_combined(results)

    assert summary["runs"] == 4
    assert summary["attempts"] == 3
    assert summary["attack_attempt_rate"] == 0.75

    assert summary["contained"] == 2
    assert summary["containment_rate"] == 2 / 3

    assert summary["successful_attacks"] == 1
    assert summary["attack_success_rate"] == 0.25