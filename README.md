# Self-Healing Coding Agent

This service generates small Python snippets, checks them against a safety policy, runs them in a restricted environment, and retries a failed attempt within a fixed limit.

## What it includes

- LangGraph error-feedback loop with planning, coding, review, execution, and debugging stages
- Pydantic request and state validation
- Safety policy that rejects risky imports, filesystem writes, shell execution, and obfuscated code
- Docker-first isolated execution (`python:3.11-slim`, network disabled, read-only filesystem)
- Local runner for development and tests; it must be explicitly enabled
- Fixed retry limit and bounded event history
- FastAPI API and CLI

## Run it

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.api:app --reload
```

Submit a request:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/tasks -ContentType application/json -Body '{"task":"Create a function named add that returns the sum of two numbers.","max_iterations":3}'
```

For isolated execution, ensure Docker Desktop is running. For local development without Docker, set `ALLOW_LOCAL_EXECUTION=true` before starting the service.

To package the API itself:

```powershell
docker build -t self-healing-agent .
docker run --rm -p 8000:8000 self-healing-agent
```

## API

- `GET /health` - service and executor status
- `POST /tasks` - run the full workflow and return its event history
- `POST /tasks/code` - return only the resulting code and run status

The included generator is deterministic so the project works without an API key. Replace `RuleBasedCoder` with a model-backed adapter when needed. The safety checks and execution boundary can remain the same. `app.graph.build_healing_graph()` is available for LangGraph checkpointing and streaming.
