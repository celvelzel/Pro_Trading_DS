# Agent Runtime

## Local development

The API runs from the repository root with the backend directory on the Python path:

```powershell
$env:PYTHONPATH="backend;."
python -m uvicorn main:app --reload
```

The frontend runs separately:

```powershell
cd lobster-quant-web
npm run dev
```

Without Redis, agent and document requests use the local inline execution path. With Redis, the `agent` queue handles agent runs, and the `compute` queue handles compute jobs and RAG ingestion.

## Compose deployment

The production-shaped local stack is defined in `compose.yaml`:

```powershell
Copy-Item .env.example .env
# Replace POSTGRES_PASSWORD before using a shared environment.
docker compose up --build
```

Startup order is database health check -> Alembic migration -> API/worker -> frontend. The API container does not create tables implicitly; migrations are the only schema source of truth. The current migration head is `0005_financial_datasets`. Financial live model configuration, data capture and local startup are described in [financial-mas-live-usage.md](financial-mas-live-usage.md).

The API exposes `/api/health/live` for process liveness, `/api/health/ready`
for database readiness, and `/metrics` for low-cardinality Prometheus text
metrics. A missing `AI_API_KEY` is reported as `AI_PROVIDER_NOT_CONFIGURED`;
the deterministic fake model and fake embedding provider remain available for
offline contract tests.

## Unified custom strategy storage

During rehearsal, copy each legacy `strategies/custom` directory and retain the originals.
Look under the API working directory's `data` directory and under `lobster_quant/data`.
Include any additional data directories used by a deployed API, scheduler or simulator.
Inspect the JSON report first. Use `--legacy-utc-offset` only when the offset is known
for every source with timestamps that lack one.

```powershell
python -m tools.migrate_custom_strategies --source C:/rehearsal/old/custom --source C:/rehearsal/new/custom --legacy-utc-offset=+08:00
python -m tools.migrate_custom_strategies --source C:/rehearsal/old/custom --source C:/rehearsal/new/custom --legacy-utc-offset=+08:00 --stage C:/rehearsal/validated-custom
```

The preview leaves the copies untouched. Staging refuses unresolved conflicts, damaged
records and a destination with different data. An identical second stage is safe.
Archive defective or ambiguous originals before resolving them on copies and rerun the preview.

During the cutover window, stop strategy writes and strategy-consuming jobs, take a
fresh backup, and restage against the latest copies. Set `STRATEGY_CUSTOM_DIR` to the
validated absolute directory. For Compose, populate the named `strategy_custom` volume
before using `/app/strategy-custom`, with files writable by the API user (UID 10001).
Verify strategy CRUD, backtests and simulation before reopening writes. Bundled
presets are read from the installed package. Trade, snapshot and historical stores
retain their own locations.

To roll back, stop writes again, export the current directory, and compare it with the
cutover manifest to retain changes and deletions. Reconcile those changes onto the
legacy stores using copies first. Clear `STRATEGY_CUSTOM_DIR`, restart the API and
check the reconciled data before reopening writes.

## Operational boundaries

- The default model provider is deterministic and offline-safe; external model calls require explicit provider configuration.
- Backtest tools create jobs and return job identifiers. Long-running work is owned by Celery workers.
- The SSE endpoint replays events by sequence number and uses `Last-Event-ID` when supplied.
- The SSE connection is bounded for local proxies and clients reconnect with `after_seq`; the REST snapshot remains authoritative.
- Uploaded documents are stored under the configured document volume and become searchable only after ingestion reaches `ready`.
- No live trading, broker order placement, OCR, or production secret provisioning is included in this upgrade.
- The recovery runner validates state transitions and event replay without claiming a full Docker fault-injection test.

## Database commands

```powershell
alembic heads
alembic upgrade head
alembic downgrade -1
```
