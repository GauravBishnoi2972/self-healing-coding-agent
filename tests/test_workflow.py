from app.executor import IsolatedExecutor
from app.models import TaskRequest
from app.workflow import HealingWorkflow


def test_successful_cycle_with_explicit_local_test_executor() -> None:
    workflow = HealingWorkflow(executor=IsolatedExecutor(allow_local=True))
    response = workflow.run(TaskRequest(task="Create an add function", max_iterations=2))
    assert response.status == "success"
    assert response.iterations == 1
    assert "def add" in response.code


def test_unavailable_executor_blocks_without_opt_in() -> None:
    class MissingDockerExecutor(IsolatedExecutor):
        @property
        def mode(self) -> str:
            return "unavailable"

    response = HealingWorkflow(executor=MissingDockerExecutor()).run(TaskRequest(task="Create an add function"))
    assert response.status == "blocked"
    assert response.iterations == 1

