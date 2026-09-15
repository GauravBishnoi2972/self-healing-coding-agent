from fastapi import FastAPI

from app.executor import IsolatedExecutor
from app.models import CodeResponse, TaskRequest, TaskResponse
from app.workflow import HealingWorkflow

app = FastAPI(title="Self-Healing Coding Agent", version="0.1.0")


@app.get("/")
def home() -> dict[str, str]:
    return {
        "message": "Self-Healing Coding Agent is running.",
        "docs": "/docs",
        "health": "/health",
        "tasks": "/tasks",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "executor": IsolatedExecutor().mode}


@app.post("/tasks", response_model=TaskResponse)
def run_task(request: TaskRequest) -> TaskResponse:
    return HealingWorkflow().run(request)


@app.post("/tasks/code", response_model=CodeResponse)
def run_task_for_code(request: TaskRequest) -> CodeResponse:
    result = HealingWorkflow().run(request)
    return CodeResponse(
        code=result.code,
        status=result.status,
        iterations=result.iterations,
        failure_reason=result.failure_reason,
    )
