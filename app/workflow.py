from __future__ import annotations

from dataclasses import dataclass, field

from app.agents import RuleBasedCoder
from app.executor import IsolatedExecutor
from app.models import AgentEvent, RunStatus, TaskRequest, TaskResponse
from app.safety import validate_code

MAX_EVENTS = 20


@dataclass
class HealingState:
    task: str
    max_iterations: int
    code: str = ""
    error: str | None = None
    iterations: int = 0
    events: list[AgentEvent] = field(default_factory=list)

    def log(self, agent: str, message: str) -> None:
        self.events.append(AgentEvent(agent=agent, message=message))
        self.events[:] = self.events[-MAX_EVENTS:]


class HealingWorkflow:
    def __init__(self, coder: RuleBasedCoder | None = None, executor: IsolatedExecutor | None = None) -> None:
        self.coder = coder or RuleBasedCoder()
        self.executor = executor or IsolatedExecutor()

    def run(self, request: TaskRequest) -> TaskResponse:
        state = HealingState(task=request.task, max_iterations=request.max_iterations)
        state.log("planner", "Prepared a small implementation plan and a verification check.")
        while state.iterations < state.max_iterations:
            state.iterations += 1
            state.code = self.coder.create(state.task) if state.iterations == 1 else self.coder.repair(state.task, state.code, state.error or "")
            state.log("coder", f"Created draft {state.iterations}.")
            decision = validate_code(state.code)
            if not decision.allowed:
                state.error = decision.reason
                state.log("safety", f"Blocked candidate: {decision.reason}")
                continue
            state.log("reviewer", "The draft passed static safety checks.")
            result = self.executor.run(state.code)
            if result.passed:
                state.log("executor", "The draft completed without errors.")
                return TaskResponse(status=RunStatus.SUCCESS, code=state.code, iterations=state.iterations, events=state.events, result=result, executor=self.executor.mode)
            state.error = result.stderr or "Process exited unsuccessfully."
            state.log("debugger", f"Run failed: {state.error[:240]}")
            if self.executor.mode == "unavailable":
                return TaskResponse(status=RunStatus.BLOCKED, code=state.code, iterations=state.iterations, events=state.events, result=result, failure_reason=state.error, executor="unavailable")
        return TaskResponse(status=RunStatus.FAILED, code=state.code, iterations=state.iterations, events=state.events, failure_reason=state.error or "Iteration budget exhausted.", executor=self.executor.mode)
