from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_DOCS = {
    "TRADEPLUS_PRO_MASTER_SPEC.md",
    "ARCHITECTURE_DECISIONS.md",
    "MODULE_BOUNDARIES.md",
    "API_CONTRACTS.md",
    "PROJECT_STRUCTURE.md",
    "DEVELOPMENT_SETUP_WINDOWS.md",
    "TESTING_STRATEGY.md",
    "SECURITY_AND_SECRETS.md",
    "PHASE_PLAN.md",
    "PHASE0_EXISTING_FILE_RECONCILIATION.md",
    "REPOSITORY_AUDIT.md",
    "zerodha_kite_contract_notes.md",
    "CANONICAL_SCHEMA.md",
    "CSV_MAPPING_GUIDE.md",
    "DATA_VALIDATION_RULES.md",
    "DATA_QUALITY_SCORING.md",
    "SCHEMA_SAFETY_GATES.md",
    "ZERODHA_CONNECTION.md",
    "ZERODHA_SECURITY.md",
    "CONNECTION_PERMISSION_MATRIX.md",
    "INSTRUMENT_MASTER_LIFECYCLE.md",
    "STATIC_IP_READINESS.md",
    "MARKET_DATA_ENGINE.md",
    "LATEST_TICK_STORE.md",
    "SUBSCRIPTION_MANAGER.md",
    "CANDLE_BUILDER.md",
    "DATA_FRESHNESS_ENGINE.md",
    "DATA_QUALITY_ENGINE.md",
    "MARKET_DATA_RECONNECT_AND_BACKLOG.md",
    "MARKET_DATA_API.md",
}

REQUIRED_SCRIPTS = {
    "setup_windows.ps1",
    "run_dev.ps1",
    "run_tests.ps1",
    "doctor.ps1",
    "verify_phase0.ps1",
}

BANNED_SERVERS = {
    "server_new.py",
    "app_v2.py",
    "backend_new.py",
    "zerodha_server.py",
    "paper_server.py",
    "backtest_server.py",
    "trade_server.py",
    "run_new_backend.py",
    "data_server.py",
    "websocket_server.py",
    "zerodha_ws_server.py",
    "run_market_data.py",
}

REQUIRED_IGNORES = {
    ".venv/",
    ".env",
    "logs/",
    "data/secrets/",
    "config/*.enc",
    "reports/",
    "**/__pycache__/",
    "node_modules/",
    "playwright-report/",
    "test-results/",
}


def test_required_phase0_files_exist() -> None:
    assert {path.name for path in (ROOT / "docs").glob("*.md")} >= REQUIRED_DOCS
    assert {path.name for path in (ROOT / "scripts").glob("*.ps1")} >= REQUIRED_SCRIPTS
    assert (ROOT / ".env.example").is_file()
    assert (ROOT / "BUILD_PHASE_STATUS.md").is_file()
    assert (ROOT / "NEXT_CODEX_HANDOFF.md").is_file()


def test_all_preexisting_root_files_still_exist() -> None:
    preexisting = {
        ".env.example",
        ".gitignore",
        "BUILD_PHASE_STATUS.md",
        "NEXT_CODEX_HANDOFF.md",
        "README.md",
        "pyproject.toml",
        "requirements-lock.txt",
    }
    assert {path.name for path in ROOT.iterdir() if path.is_file()} >= preexisting


def test_no_duplicate_server_entry_points() -> None:
    python_names = {path.name for path in ROOT.rglob("*.py") if ".venv" not in path.parts}
    assert BANNED_SERVERS.isdisjoint(python_names)
    assert (ROOT / "backend" / "main.py").is_file()


def test_gitignore_contains_safety_entries() -> None:
    entries = set((ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())
    assert entries >= REQUIRED_IGNORES


def test_connection_adapter_is_isolated_and_no_order_placement_code_exists() -> None:
    production_files = list((ROOT / "app").rglob("*.py")) + list((ROOT / "backend").rglob("*.py"))
    kite_imports = [
        path for path in production_files if "from kiteconnect" in path.read_text(encoding="utf-8")
    ]
    assert kite_imports == []
    content = "\n".join(path.read_text(encoding="utf-8") for path in production_files)
    assert "kite.place_order(" not in content
    assert "kite.modify_order(" not in content
    assert "kite.cancel_order(" not in content
    assert ".client.place_order(" not in content
    assert ".client.modify_order(" not in content
    assert ".client.cancel_order(" not in content
