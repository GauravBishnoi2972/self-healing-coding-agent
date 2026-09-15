from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class TaskRequest(BaseModel):
    task: str = Field(min_length=8, max_length=2_000)
    max_iterations: int = Field(default=3, ge=1, le=8)

    @field_validator("task")
    @classmethod
    def reject_control_characters(cls, value: str) -> str:
        if any(ord(char) < 32 and char not in "\n\t" for char in value):
            raise ValueError("task contains control characters")
        return value.strip()


class RunStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    BLOCKED = "blocked"


class ExecutionResult(BaseModel):
    passed: bool
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    timed_out: bool = False


class AgentEvent(BaseModel):
    agent: str
    message: str = Field(max_length=400)


class CodeResponse(BaseModel):
    code: str
    status: RunStatus
    iterations: int
    failure_reason: str | None = None


class TaskResponse(BaseModel):
    status: RunStatus
    code: str = ""
    iterations: int
    events: list[AgentEvent]
    result: ExecutionResult | None = None
    failure_reason: str | None = None
    executor: Literal["docker", "local", "unavailable"]
