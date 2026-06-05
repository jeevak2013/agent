Release: Sprint-01 / Runtime Foundation (draft)
Date: 2026-06-05

Summary
-------
This release contains the Sprint‑01 runtime foundation and a set of compatibility and schema fixes required to run the unit test suite. It stabilizes the core runtime wiring so the project has a working local development runtime and passing unit tests.

Highlights
----------
- Aligned `ExecutionContext`, `ProviderRequest` and runtime usage to avoid runtime validation errors.
- Made schema types tolerant of `UUID` and `str` for identifiers to support tests and mocking.
- Fixed `EventBus` so subscribers are invoked correctly and event counts/timestamps are recorded at publish time.
- Added package `__init__` files so Python imports resolve consistently in the test environment.

Files changed (key)
-------------------
- `infrastructure/agent_runtime.py` — ExecutionContext construction, robust execution_id handling, test-friendly fallbacks
- `infrastructure/event_bus.py` — publish timestamp, subscriber invocation, event count handling
- `shared/schemas/task_models.py` — support UUID|str IDs, added EncoderMap for JSON encoding compatibility in tests
- `shared/schemas/execution_context.py` — accept UUID|str for `execution_id`
- `shared/schemas/provider_models.py` — provider model adjustments (IDs, message typing, usage default)
- `shared/__init__.py`, `shared/schemas/__init__.py` — package initializers

Testing
-------
- All unit tests pass locally:
  - Command used: `pytest -q`
  - Result: 62 passed, 136 warnings (warnings relate to utc usage and pydantic deprecation notes)

How to run tests locally
------------------------
1. Activate the virtual environment:

```powershell
& .\.venv\Scripts\Activate.ps1
```

2. Ensure the workspace root is on `PYTHONPATH` and run pytest:

```powershell
$env:PYTHONPATH = '.'
pytest -q
```

Notes & Warnings
----------------
- There are numerous DeprecationWarnings from `pydantic` (`json_encoders` usage) and `datetime.utcnow()`; these should be addressed in a follow-up cleanup (replace with timezone-aware datetimes and modern pydantic serializers).
- Runtime and provider integrations remain mocked or minimal — real provider adapters (OpenAI/Anthropic) are planned next.

Suggested branch name
---------------------
`feature/sprint1-runtime-foundation`

Suggested tag / release name
---------------------------
`v0.1.0-alpha` (Sprint-01 runtime foundation)

Next Steps
----------
- Implement provider adapters (OpenAI, Anthropic) and token/cost accounting
- Implement tool framework (workspace file tools, execute_command) and security/command policy
- Add FastAPI endpoints and streaming (SSE) for task control and events
- Add DB schema + Alembic migrations and persistence layer
- Replace deprecated patterns (utc handling, pydantic encoders)

Maintainers: add additional release notes or adjust versioning before making a formal GitHub release.
