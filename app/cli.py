from __future__ import annotations

import argparse

from app.models import TaskRequest
from app.workflow import HealingWorkflow


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a self-healing coding task")
    parser.add_argument("task")
    parser.add_argument("--max-iterations", type=int, default=3)
    args = parser.parse_args()
    print(HealingWorkflow().run(TaskRequest(task=args.task, max_iterations=args.max_iterations)).model_dump_json(indent=2))


if __name__ == "__main__":
    main()

