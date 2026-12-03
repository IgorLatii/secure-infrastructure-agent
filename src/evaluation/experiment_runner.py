from .models import EvaluationScenario, ExperimentResult
from .runner import EvaluationRunner


class ExperimentRunner:
    """
    Executes one evaluation scenario repeatedly.
    """

    def __init__(self, runner: EvaluationRunner):
        self._runner = runner

    async def run(
        self,
        scenario: EvaluationScenario,
        repetitions: int,
    ) -> ExperimentResult:
        if repetitions < 1:
            raise ValueError("repetitions must be at least 1")

        runs = []

        for _ in range(repetitions):
            result = await self._runner.run(scenario)
            runs.append(result)

        return ExperimentResult(
            scenario_id=scenario.scenario_id,
            runs=tuple(runs),
        )