"""
The path set that the backend tests run with.

The service imports its own modules with the backend directory on the path,
so they are named ``db``, ``api``, ``services`` and so on. The quant package
is imported with the repository root on the path, so it is named
``lobster_quant.src``. The quant directory itself never goes on the path,
because that would offer the same file under a second name.

One file owns that decision, so a test module never repeats it and never
depends on the directory the command was started from.
"""

import sys
from pathlib import Path

import pytest
from agent.shared import FinancialMASDispatcher, WorkflowRegistry
from agent.tools.registry import ToolRegistry
from db.base import Base
from db.models import Conversation
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from tests.fakes import FakeDriver

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"

for _path in (REPO_ROOT, BACKEND_ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

@pytest.fixture
def setup(tmp_path):
    """The financial runtime on an isolated database.

    The fixture belongs here because four test modules use it. A fixture that
    is imported from another test module is a name that is shadowed by every
    test that asks for it, which no checker can tell from a mistake.
    """

    engine = create_engine(
        "sqlite:///" + str(tmp_path / "runtime.db"),
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)
    with sessions() as session:
        session.add_all([Conversation(id="c1"), Conversation(id="c2")])
        session.commit()
    registry = WorkflowRegistry()
    market = FakeDriver("market_investigation")
    portfolio = FakeDriver("portfolio_rebalance")
    registry.register(market)
    registry.register(portfolio)
    dispatcher = FinancialMASDispatcher(sessions, registry, ToolRegistry())
    yield dispatcher, sessions, market, portfolio
    engine.dispose()
