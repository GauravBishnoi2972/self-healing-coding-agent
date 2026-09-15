from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from app.models import ExecutionResult


class IsolatedExecutor:
    def __init__(self, allow_local: bool | None = None) -> None:
        self.allow_local = allow_local if allow_local is not None else os.getenv("ALLOW_LOCAL_EXECUTION") == "true"

    @property
    def mode(self) -> str:
        if shutil.which("docker"):
            return "docker"
        return "local" if self.allow_local else "unavailable"

    def run(self, code: str) -> ExecutionResult:
        if self.mode == "unavailable":
            return ExecutionResult(passed=False, stderr="Docker is unavailable; local execution is disabled.", exit_code=125)
        if self.mode == "local":
            return self._run_local(code)
        sandbox_root = Path(os.getenv("AGENT_SANDBOX_DIR", ".agent-sandbox")).resolve()
        sandbox_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="healing-agent-", dir=sandbox_root) as directory:
            source = Path(directory) / "solution.py"
            source.write_text(code, encoding="utf-8")
            command = self._docker_command(directory) if self.mode == "docker" else ["python", "-I", str(source)]
            try:
                completed = subprocess.run(command, capture_output=True, text=True, timeout=8, check=False)
                return ExecutionResult(passed=completed.returncode == 0, stdout=completed.stdout[-4_000:], stderr=completed.stderr[-4_000:], exit_code=completed.returncode)
            except subprocess.TimeoutExpired:
                return ExecutionResult(passed=False, stderr="Execution exceeded the 8 second limit.", exit_code=124, timed_out=True)

    @staticmethod
    def _run_local(code: str) -> ExecutionResult:
        try:
            completed = subprocess.run(["python", "-I", "-c", code], capture_output=True, text=True, timeout=8, check=False)
            return ExecutionResult(passed=completed.returncode == 0, stdout=completed.stdout[-4_000:], stderr=completed.stderr[-4_000:], exit_code=completed.returncode)
        except subprocess.TimeoutExpired:
            return ExecutionResult(passed=False, stderr="Execution exceeded the 8 second limit.", exit_code=124, timed_out=True)

    @staticmethod
    def _docker_command(directory: str) -> list[str]:
        mounted = f"{Path(directory).resolve()}:/workspace:ro"
        return ["docker", "run", "--rm", "--network=none", "--read-only", "--pids-limit=64", "--memory=128m", "--cpus=0.5", "--security-opt=no-new-privileges", "-v", mounted, "-w", "/workspace", "python:3.11-slim", "python", "-I", "solution.py"]
