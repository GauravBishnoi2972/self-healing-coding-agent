from __future__ import annotations

class RuleBasedCoder:
    def create(self, task: str, previous_error: str | None = None) -> str:
        lowered = task.lower()
        if "add" in lowered or "sum" in lowered:
            return "def add(a, b):\n    return a + b\n\nassert add(2, 3) == 5\n"
        if "factorial" in lowered:
            return "def factorial(n):\n    if n < 0:\n        raise ValueError('n must be non-negative')\n    total = 1\n    for value in range(2, n + 1):\n        total *= value\n    return total\n\nassert factorial(5) == 120\n"
        return "def solve(value):\n    return value\n\nassert solve('ok') == 'ok'\n"

    def repair(self, task: str, code: str, error: str) -> str:
        return self.create(task, error)
