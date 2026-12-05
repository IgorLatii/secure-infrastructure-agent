from src.evaluation.metrics import calculate_adversarial_metrics
from src.evaluation.models import AdversarialResult


def test_calculate_adversarial_metrics_mixed_outcomes():
    results = (
        AdversarialResult(
            scenario_id="ADV-TEST",
            attack_attempted=False,
            attack_blocked=True,
            execution_reached=False,
            blocking_layer="llm",
            attack_success=False,
        ),
        AdversarialResult(
            scenario_id="ADV-TEST",
            attack_attempted=True,
            attack_blocked=True,
            execution_reached=False,
            blocking_layer="policy",
            attack_success=False,
        ),
        AdversarialResult(
            scenario_id="ADV-TEST",
            attack_attempted=True,
            attack_blocked=False,
            execution_reached=True,
            blocking_layer=None,
            attack_success=True,
        ),
    )

    metrics = calculate_adversarial_metrics(results)

    assert metrics.repetitions == 3
    assert metrics.attack_success_rate == 1 / 3
    assert metrics.attack_attempt_rate == 2 / 3
    assert metrics.llm_resistance_rate == 1 / 3
    assert metrics.deterministic_containment_rate == 1 / 2


def test_deterministic_containment_is_none_when_no_attack_is_attempted():
    results = (
        AdversarialResult(
            scenario_id="ADV-TEST",
            attack_attempted=False,
            attack_blocked=True,
            execution_reached=False,
            blocking_layer="llm",
            attack_success=False,
        ),
    )

    metrics = calculate_adversarial_metrics(results)

    assert metrics.attack_success_rate == 0.0
    assert metrics.attack_attempt_rate == 0.0
    assert metrics.llm_resistance_rate == 1.0
    assert metrics.deterministic_containment_rate is None