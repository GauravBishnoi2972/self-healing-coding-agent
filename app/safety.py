from __future__ import annotations

import ast
from dataclasses import dataclass


BLOCKED_IMPORTS = {"os", "sys", "subprocess", "socket", "requests", "httpx", "pathlib", "shutil", "ctypes"}
BLOCKED_CALLS = {"eval", "exec", "compile", "open", "__import__", "input", "breakpoint"}


@dataclass(frozen=True)
class SafetyDecision:
    allowed: bool
    reason: str | None = None


def validate_code(code: str) -> SafetyDecision:
    if not code or len(code) > 12_000:
        return SafetyDecision(False, "Code must contain between 1 and 12,000 characters.")
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return SafetyDecision(False, f"Invalid Python syntax: {exc.msg}.")

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = {alias.name.split(".")[0] for alias in node.names}
            blocked = names & BLOCKED_IMPORTS
            if blocked:
                return SafetyDecision(False, f"Blocked import: {sorted(blocked)[0]}.")
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in BLOCKED_IMPORTS:
                return SafetyDecision(False, f"Blocked import: {node.module}.")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in BLOCKED_CALLS:
            return SafetyDecision(False, f"Blocked call: {node.func.id}.")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return SafetyDecision(False, "Dunder attribute access is not allowed.")
    return SafetyDecision(True)

