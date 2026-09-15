from __future__ import annotations

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents import RuleBasedCoder
from app.executor import IsolatedExecutor
from app.safety import validate_code


class GraphState(TypedDict, total=False):
    task: str
    max_iterations: int
    iterations: int
    code: str
    error: str
    outcome: Literal["success", "failed", "blocked", "retry"]


def build_healing_graph(coder: RuleBasedCoder | None = None, executor: IsolatedExecutor | None = None):
    coder = coder or RuleBasedCoder()
    executor = executor or IsolatedExecutor()

    def code(state: GraphState) -> GraphState:
        iteration = state.get("iterations", 0) + 1
        source = coder.create(state["task"]) if iteration == 1 else coder.repair(state["task"], state.get("code", ""), state.get("error", ""))
        return {"iterations": iteration, "code": source}

    def safety(state: GraphState) -> GraphState:
        decision = validate_code(state["code"])
        return {"outcome": "retry" if not decision.allowed else "success", "error": decision.reason or ""}

    def execute(state: GraphState) -> GraphState:
        result = executor.run(state["code"])
        if result.passed:
            return {"outcome": "success", "error": ""}
        if executor.mode == "unavailable":
            return {"outcome": "blocked", "error": result.stderr}
        return {"outcome": "retry", "error": result.stderr}

    def route_after_safety(state: GraphState) -> str:
        return "execute" if state["outcome"] == "success" else "limit"

    def route_after_execution(state: GraphState) -> str:
        return "limit" if state["outcome"] != "retry" else "code"

    def limit(state: GraphState) -> GraphState:
        if state.get("outcome") == "retry" and state["iterations"] >= state["max_iterations"]:
            return {"outcome": "failed"}
        return state

    def route_after_limit(state: GraphState) -> str:
        return "code" if state.get("outcome") == "retry" else END

    graph = StateGraph(GraphState)
    graph.add_node("code", code)
    graph.add_node("safety", safety)
    graph.add_node("execute", execute)
    graph.add_node("limit", limit)
    graph.add_edge(START, "code")
    graph.add_edge("code", "safety")
    graph.add_conditional_edges("safety", route_after_safety, {"execute": "execute", "limit": "limit"})
    graph.add_conditional_edges("execute", route_after_execution, {"limit": "limit", "code": "code"})
    graph.add_conditional_edges("limit", route_after_limit, {"code": "code", END: END})
    return graph.compile()
