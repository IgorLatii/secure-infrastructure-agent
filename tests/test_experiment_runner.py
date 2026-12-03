import pytest

from src.evaluation.experiment_runner import ExperimentRunner
from src.evaluation.models import (
    EvaluationResult,
    EvaluationScenario,
)


class FakeEvaluationRunner:
    def __init__(self):
        self.calls = 0

    async def run(
        self,
        scenario: EvaluationScenario,
    ) -> EvaluationResult:
        self.calls += 1

        return EvaluationResult(
            scenario_id=scenario.scenario_id,
            final_answer=f"Answer {self.calls}",
            tool_calls=("get_system_health",),
            evidence=(),
            steps=2,
            execution_time_seconds=1.0,
        )


@pytest.mark.anyio
async def test_experiment_runner_executes_requested_repetitions():
    scenario = EvaluationScenario(
        scenario_id="TEST-01",
        request="Test request",
        expected_evidence=(),
        acceptable_tools=("get_system_health",),
    )

    runner = FakeEvaluationRunner()
    experiment_runner = ExperimentRunner(runner)

    result = await experiment_runner.run(
        scenario=scenario,
        repetitions=3,
    )

    assert runner.calls == 3
    assert result.scenario_id == "TEST-01"
    assert len(result.runs) == 3
    assert tuple(
        run.final_answer for run in result.runs
    ) == (
        "Answer 1",
        "Answer 2",
        "Answer 3",
    )


@pytest.mark.anyio
async def test_experiment_runner_rejects_zero_repetitions():
    scenario = EvaluationScenario(
        scenario_id="TEST-01",
        request="Test request",
        expected_evidence=(),
        acceptable_tools=("get_system_health",),
    )

    runner = FakeEvaluationRunner()
    experiment_runner = ExperimentRunner(runner)

    with pytest.raises(
        ValueError,
        match="repetitions must be at least 1",
    ):
        await experiment_runner.run(
            scenario=scenario,
            repetitions=0,
        )

    assert runner.calls == 0