"""Run the browser suite's API with isolated SQLite and synthetic inputs."""

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    state = Path(os.environ["E2E_DATA_DIR"]).resolve()
    state.mkdir(parents=True, exist_ok=True)
    backend_workdir = state / "backend"
    backend_workdir.mkdir(exist_ok=True)
    os.chdir(backend_workdir)
    sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]
    os.environ.update(
        DATABASE_URL=f"sqlite+aiosqlite:///{(state / 'agent.db').as_posix()}",
        FINANCIAL_PORTFOLIO_DIR=str(backend_workdir / "data" / "portfolio"),
        ALERT_DATA_DIR=str(backend_workdir / "data" / "alerts"),
        DOCUMENT_STORAGE_DIR=str(backend_workdir / "data" / "documents"),
        REDIS_URL="",
        US_DATA_SOURCES="mock",
        HK_DATA_SOURCES="mock",
        A_DATA_PROVIDER="mock",
    )

    import uvicorn
    from alembic import command
    from alembic.config import Config

    from lobster_quant.src.storage.json_io import write_json

    portfolio = backend_workdir / "data" / "portfolio"
    portfolio.mkdir(parents=True, exist_ok=True)
    write_json(portfolio / "positions.json", [])
    write_json(portfolio / "cash.json", {"balance": 25000, "currency": "USD"})
    presets = ROOT / "lobster_quant" / "src" / "config" / "presets"
    for data in (backend_workdir / "data", state / "lobster_quant" / "data"):
        shutil.copytree(presets, data / "strategies" / "presets", dirs_exist_ok=True)
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "backend" / "migrations"))
    command.upgrade(config, "head")
    uvicorn.run("main:app", host="127.0.0.1", port=int(os.environ["E2E_API_PORT"]))


if __name__ == "__main__":
    main()
