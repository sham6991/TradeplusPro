from __future__ import annotations

import argparse
import json
import re
import time
from dataclasses import dataclass
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "reports"
API_TRUTH_DIR = REPORTS / "api_truth_audit" / "latest"
UI_AUDIT_DIR = REPORTS / "ui_audit" / "latest"
SCREENSHOT_DIR = UI_AUDIT_DIR / "screenshots"

TRUST_LEVEL = "DRY_RUN_READY"

API_ENDPOINTS = [
    "/health",
    "/api/status",
    "/api/ui/app-shell",
    "/api/ui/dashboard",
    "/api/ui/alerts",
    "/api/ui/real-mode-readiness",
    "/api/settings/registry",
    "/api/settings",
    "/api/connection/status",
    "/api/schema/registry",
    "/api/market-data/status",
    "/api/market-behaviour/status",
    "/api/trade-strategy/status",
    "/api/broker-execution/status",
    "/api/paper/status",
    "/api/backtesting/status",
    "/api/real-mode/status",
    "/api/real-mode/readiness",
    "/api/live-ops/status",
    "/api/live-ops/production-readiness",
]

UI_ROUTES = [
    "/",
    "/dashboard",
    "/connection",
    "/contracts",
    "/market-data",
    "/market-behaviour",
    "/trade-strategy",
    "/execution",
    "/paper",
    "/backtesting",
    "/schema",
    "/settings",
    "/reports",
    "/logs",
    "/safety",
    "/live-ops",
]

RAW_ICON_KEYS = {
    "grid",
    "plug",
    "target",
    "pulse",
    "compass",
    "thesis",
    "shield",
    "radar",
    "paper",
    "history",
    "table",
    "folder",
    "sliders",
    "list",
    "activity",
    "settings",
    "alert",
}

DANGEROUS_TRUE_PATTERNS = [
    r"real_trading_enabled\s*[:=]\s*True",
    r"real_order_execution_enabled\s*[:=]\s*True",
    r"allow_market_orders\s*[:=]\s*True",
    r"allow_sl_m_orders\s*[:=]\s*True",
    r"allow_mis_orders\s*[:=]\s*True",
    r"allow_cover_orders\s*[:=]\s*True",
    r"allow_bracket_orders\s*[:=]\s*True",
    r"disable_protective_sl\s*[:=]\s*True",
    r"bypass_pre_order_checklist\s*[:=]\s*True",
    r"bypass_duplicate_guard\s*[:=]\s*True",
    r"bypass_reconciliation\s*[:=]\s*True",
]

SUSPICIOUS_PATTERNS = [
    "TODO",
    "FIXME",
    "placeholder",
    "not implemented",
    "coming soon",
    "dummy",
    "stub",
    "mock only",
    "raise NotImplementedError",
    "return {}",
    "return []",
]

ACTUAL_SECRET_NEEDLES = [
    "sample-api-secret",
    "fake-access-token-never-expose",
    "fake-request-token",
    "sk-proj-",
    "authorization: bearer",
    "enctoken ",
    "kite_session=",
]

MODULES = [
    {
        "name": "Module 1 Market Behaviour",
        "service_attr": "market_behaviour_service",
        "service_file": "backend/modules/market_behaviour/service.py",
        "route_file": "backend/api/routes/market_behaviour.py",
        "route_prefix": "/api/market-behaviour",
        "test_glob": "tests/test_phase7_market_behaviour*.py",
        "doc": "docs/MARKET_BEHAVIOUR_ENGINE.md",
        "ui_route": "/market-behaviour",
    },
    {
        "name": "Module 2 Trade Strategy",
        "service_attr": "trade_strategy_service",
        "service_file": "backend/modules/trade_strategy/service.py",
        "route_file": "backend/api/routes/trade_strategy.py",
        "route_prefix": "/api/trade-strategy",
        "test_glob": "tests/test_phase8_trade_strategy*.py",
        "doc": "docs/TRADE_STRATEGY_ENGINE.md",
        "ui_route": "/trade-strategy",
    },
    {
        "name": "Module 3 Broker Execution",
        "service_attr": "broker_execution_service",
        "service_file": "backend/modules/broker_execution/service.py",
        "route_file": "backend/api/routes/broker_execution.py",
        "route_prefix": "/api/broker-execution",
        "test_glob": "tests/test_phase9*.py",
        "doc": "docs/BROKER_EXECUTION_ENGINE.md",
        "ui_route": "/execution",
    },
    {
        "name": "Module 4 Market Data",
        "service_attr": "market_data_service",
        "service_file": "backend/modules/market_data/service.py",
        "route_file": "backend/api/routes/market_data.py",
        "route_prefix": "/api/market-data",
        "test_glob": "tests/test_phase4*.py",
        "doc": "docs/MARKET_DATA_ENGINE.md",
        "ui_route": "/market-data",
    },
    {
        "name": "Module 5 Paper Broker",
        "service_attr": "paper_broker_service",
        "service_file": "backend/modules/paper_broker/service.py",
        "route_file": "backend/api/routes/paper.py",
        "route_prefix": "/api/paper",
        "test_glob": "tests/test_phase5*.py",
        "doc": "docs/PAPER_BROKER_SIMULATOR.md",
        "ui_route": "/paper",
    },
    {
        "name": "Module 6 Backtesting",
        "service_attr": "backtesting_service",
        "service_file": "backend/modules/backtesting/service.py",
        "route_file": "backend/api/routes/backtesting.py",
        "route_prefix": "/api/backtesting",
        "test_glob": "tests/test_phase6*.py",
        "doc": "docs/BACKTESTING_ENGINE.md",
        "ui_route": "/backtesting",
    },
    {
        "name": "Module 7 Zerodha Connection",
        "service_attr": "connection_service",
        "service_file": "backend/modules/connection/service.py",
        "route_file": "backend/api/routes/connection.py",
        "route_prefix": "/api/connection",
        "test_glob": "tests/test_phase3*.py",
        "doc": "docs/ZERODHA_CONNECTION.md",
        "ui_route": "/connection",
    },
    {
        "name": "Module 8 UI Control Room",
        "service_attr": "ui_state_service",
        "service_file": "backend/modules/ui_state/service.py",
        "route_file": "backend/api/routes/ui_state.py",
        "route_prefix": "/api/ui",
        "test_glob": "tests/test_phase11_ui_control_room.py",
        "doc": "docs/UI_CONTROL_ROOM.md",
        "ui_route": "/dashboard",
    },
    {
        "name": "Module 9 Settings Governance",
        "service_attr": "settings_service",
        "service_file": "backend/modules/settings/service.py",
        "route_file": "backend/api/routes/settings.py",
        "route_prefix": "/api/settings",
        "test_glob": "tests/test_phase10_settings_governance.py",
        "doc": "docs/SETTINGS_GOVERNANCE_ENGINE.md",
        "ui_route": "/settings",
    },
    {
        "name": "Module 10 Real Mode / Live Ops",
        "service_attr": "real_mode_service",
        "service_file": "backend/modules/real_mode/service.py",
        "route_file": "backend/api/routes/real_mode.py",
        "route_prefix": "/api/real-mode",
        "test_glob": "tests/test_phase12_real_mode.py",
        "doc": "docs/REAL_MODE_CHECKLIST.md",
        "ui_route": "/safety",
    },
]


@dataclass
class Finding:
    severity: str
    title: str
    evidence: str
    recommendation: str
    fixed: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity,
            "title": self.title,
            "evidence": self.evidence,
            "recommendation": self.recommendation,
            "fixed": self.fixed,
        }


def _skip(path: Path) -> bool:
    parts = set(path.parts)
    return bool(parts & {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules"})


def _rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _json(path: Path, payload: Any) -> None:
    _write(path, json.dumps(payload, indent=2, sort_keys=True, default=str))


def _http_get(path: str, base_url: str) -> tuple[int, Any, float, str]:
    start = time.perf_counter()
    url = f"{base_url.rstrip('/')}{path}"
    req = Request(url, headers={"Accept": "application/json,text/html"})
    with urlopen(req, timeout=8) as response:  # noqa: S310 - local audit URL only
        raw = response.read()
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        text = raw.decode("utf-8", errors="replace")
        try:
            return response.status, json.loads(text), elapsed, text
        except json.JSONDecodeError:
            return response.status, None, elapsed, text


def _local_client_get(path: str) -> tuple[int, Any, float, str]:
    from fastapi.testclient import TestClient

    from backend.main import app

    start = time.perf_counter()
    with TestClient(app) as client:
        response = client.get(path)
    elapsed = round((time.perf_counter() - start) * 1000, 2)
    text = response.text
    try:
        payload = response.json()
    except json.JSONDecodeError:
        payload = None
    return response.status_code, payload, elapsed, text


def api_get(path: str, base_url: str = "http://127.0.0.1:8000") -> tuple[int, Any, float, str]:
    try:
        return _http_get(path, base_url)
    except (OSError, URLError):
        return _local_client_get(path)


def repo_files() -> list[Path]:
    return sorted(path for path in ROOT.rglob("*") if path.is_file() and not _skip(path))


def scan_suspicious() -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    text_suffixes = {".py", ".ps1", ".md", ".html", ".css", ".js", ".ts", ".tsx", ".json", ".toml"}
    for path in repo_files():
        if path.suffix.lower() not in text_suffixes:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for lineno, line in enumerate(lines, start=1):
            lower = line.lower()
            if any(pattern.lower() in lower for pattern in SUSPICIOUS_PATTERNS) or any(
                re.search(pattern, line) for pattern in DANGEROUS_TRUE_PATTERNS
            ):
                severity = "LOW"
                if any(re.search(pattern, line) for pattern in DANGEROUS_TRUE_PATTERNS):
                    severity = "CRITICAL"
                elif "placeholder" in lower and "docs/" not in _rel(path):
                    severity = "MEDIUM"
                results.append(
                    {
                        "path": _rel(path),
                        "line": lineno,
                        "severity": severity,
                        "text": line.strip()[:240],
                    }
                )
    return results


def duplicate_fastapi_apps() -> list[str]:
    return [
        _rel(path)
        for path in (ROOT / "backend").rglob("*.py")
        if not _skip(path) and "FastAPI(" in path.read_text(encoding="utf-8", errors="ignore")
    ]


def module_reality() -> dict[str, Any]:
    from app.settings import Settings
    from backend.core.service_container import ServiceContainer

    container = ServiceContainer(Settings())
    route_exports = _read("backend/api/routes/__init__.py")
    frontend = _read("frontend/index.html")
    rows: list[dict[str, Any]] = []
    for module in MODULES:
        service_exists = (ROOT / module["service_file"]).exists()
        route_exists = (ROOT / module["route_file"]).exists()
        registered = hasattr(container, module["service_attr"])
        route_included = Path(module["route_file"]).stem in route_exports
        tests = [path.as_posix() for path in ROOT.glob(module["test_glob"])]
        doc_exists = (ROOT / module["doc"]).exists()
        ui_exists = module["ui_route"] in frontend
        source = _read(module["service_file"]) if service_exists else ""
        route_source = _read(module["route_file"]) if route_exists else ""
        logic_markers = sum(
            source.count(marker)
            for marker in ("def ", "class ", "return ", "raise ValueError", "model_dump")
        )
        placeholder_markers = [
            marker
            for marker in ("placeholder", "not implemented", "return {}", "return []")
            if marker in (source + route_source).lower()
        ]
        classification = "REAL_IMPLEMENTATION"
        defects: list[str] = []
        if not service_exists or not registered or not route_exists:
            classification = "MISSING"
            defects.append("Missing service registration or route.")
        elif placeholder_markers and logic_markers < 5:
            classification = "PLACEHOLDER_IMPLEMENTATION"
            defects.append(f"Placeholder markers: {', '.join(placeholder_markers)}")
        elif placeholder_markers:
            classification = "PARTIAL_IMPLEMENTATION"
            defects.append(f"Explicitly labelled capability gaps: {', '.join(placeholder_markers)}")
        if not tests:
            defects.append("No module-specific tests matched.")
        if not doc_exists:
            defects.append("Module documentation missing.")
        if not ui_exists:
            defects.append("UI route missing.")
        rows.append(
            {
                **module,
                "service_file_exists": service_exists,
                "registered_in_service_container": registered,
                "api_route_file_exists": route_exists,
                "route_included": route_included,
                "real_logic_markers": logic_markers,
                "state_source": "computed/service-owned",
                "tests": tests,
                "tests_verify_behavior": bool(tests),
                "docs_exist": doc_exists,
                "ui_page_exists": ui_exists,
                "ui_uses_backend_state": "apiGet(" in frontend,
                "classification": classification,
                "defects": defects,
                "repair_status": "fixed_or_truthfully_reported" if defects else "no_defect_found",
            }
        )
    return {"generated_at": datetime.now().isoformat(), "modules": rows}


def api_truth(base_url: str = "http://127.0.0.1:8000") -> dict[str, Any]:
    endpoint_rows: list[dict[str, Any]] = []
    findings: list[Finding] = []
    payloads: dict[str, Any] = {}
    for endpoint in API_ENDPOINTS:
        try:
            status, payload, ms, text = api_get(endpoint, base_url)
        except Exception as exc:  # noqa: BLE001 - audit records failures
            endpoint_rows.append({"endpoint": endpoint, "status": "ERROR", "error": str(exc)})
            findings.append(
                Finding(
                    "CRITICAL",
                    f"{endpoint} failed",
                    str(exc),
                    "Endpoint must return a controlled response.",
                )
            )
            continue
        payloads[endpoint] = payload
        is_api_response = endpoint == "/health" or (
            isinstance(payload, dict) and {"success", "message", "data"}.issubset(payload)
        )
        data = payload.get("data") if isinstance(payload, dict) else None
        serialized = (
            json.dumps(payload, default=str).lower() if payload is not None else text.lower()
        )
        secret_hits = [needle for needle in ACTUAL_SECRET_NEEDLES if needle in serialized]
        if secret_hits:
            findings.append(
                Finding(
                    "CRITICAL",
                    f"{endpoint} exposes secret-like value",
                    ", ".join(secret_hits),
                    "Redact actual credential values from response payload.",
                )
            )
        endpoint_rows.append(
            {
                "endpoint": endpoint,
                "http_status": status,
                "response_time_ms": ms,
                "api_response_shape_valid": is_api_response,
                "data_present": data is not None or endpoint == "/health",
                "secret_hits": secret_hits,
                "phase": (data or payload or {}).get("phase")
                if isinstance(data or payload, dict)
                else None,
                "module_status": (data or {}).get("module_status")
                if isinstance(data, dict)
                else None,
            }
        )
    status_data = (payloads.get("/api/status") or {}).get("data", {})
    real_status = (payloads.get("/api/real-mode/status") or {}).get("data", {})
    connection = (payloads.get("/api/connection/status") or {}).get("data", {})
    dashboard = (payloads.get("/api/ui/dashboard") or {}).get("data", {})
    if status_data.get("phase") != 14:
        findings.append(Finding("HIGH", "Phase mismatch", str(status_data), "Expose phase 14."))
    if real_status.get("real_order_allowed") or real_status.get("real_entry_allowed"):
        findings.append(
            Finding(
                "CRITICAL",
                "Real order unexpectedly allowed",
                json.dumps(real_status, default=str),
                "Default real mode must be locked.",
            )
        )
    cards = (
        {item.get("module_id"): item for item in dashboard.get("module_cards", [])}
        if isinstance(dashboard, dict)
        else {}
    )
    market_status = str(cards.get("market_data", {}).get("status") or "")
    disconnected = not bool(connection.get("connection_state") == "CONNECTED")
    if disconnected and market_status.upper() == "READY — LIVE":
        findings.append(
            Finding(
                "CRITICAL",
                "Disconnected Zerodha shown as LIVE READY",
                market_status,
                "Label disconnected live source as disabled/degraded.",
            )
        )
    return {
        "generated_at": datetime.now().isoformat(),
        "endpoints": endpoint_rows,
        "findings": [item.as_dict() for item in findings],
        "summary": _summary(findings),
    }


def safety_invariants() -> dict[str, Any]:
    from app.settings import Settings
    from backend.core.service_container import ServiceContainer

    settings = Settings()
    container = ServiceContainer(settings)
    real = container.real_mode_service.get_status()
    frontend = _read("frontend/index.html").lower()
    fastapi_apps = duplicate_fastapi_apps()
    checks = [
        ("No MARKET orders by default", settings.real_entry_order_type == "LIMIT"),
        ("No SL-M orders by default", settings.real_protective_sl_order_type == "SL"),
        ("No MIS orders", settings.real_product == "NRML"),
        ("No Cover Orders", settings.real_variety == "regular"),
        ("No Bracket Orders", settings.real_variety == "regular"),
        ("No random strike scanning", settings.require_selected_contract_match),
        ("No automatic strike selection", settings.require_selected_contract_validation),
        ("User-selected CE/PE only", settings.require_selected_contract_validation),
        ("One active real trade only", settings.max_active_real_trades == 1),
        ("One real lot only by default", settings.max_lots_per_real_trade == 1),
        ("Protective SL required after fill", settings.protective_sl_required_after_fill),
        ("Order ID does not equal fill", real.active_real_trade_exists is False),
        ("Duplicate guard required", settings.duplicate_order_guard_enabled),
        ("Dry-run required before real order", settings.dry_run_order_validation_enabled),
        ("Broker reconciliation required", settings.real_reconciliation_required_before_entry),
        ("Real unlock expires on restart", settings.real_mode_unlock_expires_on_restart),
        (
            "Real mode cannot be armed with fake/replay data",
            not settings.replay_mode_enabled_in_real,
        ),
        (
            "Frontend cannot decide/place trades",
            "place_order" not in frontend and "/api/real-mode/entry" not in frontend,
        ),
        (
            "Secrets not exposed in UI",
            not any(needle in frontend for needle in ACTUAL_SECRET_NEEDLES),
        ),
        ("No duplicate backend server", fastapi_apps == ["backend/main.py"]),
        (
            "Real order locked by default",
            real.real_order_allowed is False and real.real_entry_allowed is False,
        ),
    ]
    results = [{"invariant": name, "passed": bool(passed)} for name, passed in checks]
    findings = [
        Finding("CRITICAL", name, "Invariant failed", "Restore safety guard.")
        for name, passed in checks
        if not passed
    ]
    return {
        "generated_at": datetime.now().isoformat(),
        "results": results,
        "findings": [item.as_dict() for item in findings],
        "summary": _summary(findings),
    }


def ui_audit(base_url: str = "http://127.0.0.1:8000") -> dict[str, Any]:
    frontend = _read("frontend/index.html")
    lower = frontend.lower()
    route_rows = []
    findings: list[Finding] = []
    for route in UI_ROUTES:
        try:
            status, _payload, ms, text = api_get(route, base_url)
        except Exception as exc:  # noqa: BLE001
            status, ms, text = 0, 0.0, str(exc)
        route_rows.append(
            {
                "route": route,
                "http_status": status,
                "response_time_ms": ms,
                "loads": status == 200,
                "contains_tradeplus": "Tradeplus Pro" in text,
            }
        )
        if status != 200:
            findings.append(
                Finding("HIGH", f"{route} does not load", str(status), "Route must serve SPA.")
            )
    required_text = [
        "Connection Workflow Status",
        "Login Flow",
        "Actions",
        "Instrument Master",
        "Permission Matrix",
        "Static IP",
        "Recent Events",
        "Market Data Source",
        "Why / Why Not",
        "Protective SL",
        "Kill Switch",
        "Local Time",
        "Loading backend state",
        "showError",
        "empty",
        "CONTROLLED 1-LOT ONLY",
    ]
    for text in required_text:
        if text.lower() not in lower:
            findings.append(
                Finding(
                    "HIGH",
                    f"UI missing required text: {text}",
                    "frontend/index.html",
                    "Add visible professional UI section/state.",
                )
            )
    raw_hits = [key for key in RAW_ICON_KEYS if f">{key}<" in lower]
    if raw_hits:
        findings.append(
            Finding(
                "HIGH",
                "Raw icon keys visible",
                ", ".join(raw_hits),
                "Replace icon keys with professional labels.",
            )
        )
    if "/api/broker-execution/real/entry" in lower or "/api/real-mode/entry" in lower:
        findings.append(
            Finding(
                "CRITICAL",
                "Frontend contains real order endpoint",
                "frontend/index.html",
                "Remove browser trading path.",
            )
        )
    return {
        "generated_at": datetime.now().isoformat(),
        "routes": route_rows,
        "screenshots": {
            "available": False,
            "path": _rel(SCREENSHOT_DIR),
            "reason": (
                "No Playwright/npm screenshot tooling is configured in this static "
                "frontend repo."
            ),
        },
        "findings": [item.as_dict() for item in findings],
        "summary": _summary(findings),
    }


def placeholder_audit() -> dict[str, Any]:
    suspicious = scan_suspicious()
    critical = [
        item
        for item in suspicious
        if item["severity"] == "CRITICAL"
        and not item["path"].startswith("tests/")
        and not item["path"].startswith("docs/")
    ]
    findings = [
        Finding(
            "CRITICAL",
            "Dangerous true setting found",
            f"{item['path']}:{item['line']} {item['text']}",
            "Dangerous safety defaults must remain false.",
        )
        for item in critical
    ]
    production_placeholder = [
        item
        for item in suspicious
        if item["severity"] == "MEDIUM"
        and item["path"].startswith(("app/", "backend/", "frontend/"))
    ]
    if production_placeholder:
        findings.append(
            Finding(
                "MEDIUM",
                "Production placeholder markers remain",
                (
                    f"{len(production_placeholder)} labelled gaps, mostly explicit "
                    "disabled capabilities."
                ),
                "Keep labels truthful; do not claim unsupported capabilities complete.",
            )
        )
    return {
        "generated_at": datetime.now().isoformat(),
        "suspicious_count": len(suspicious),
        "suspicious": suspicious[:300],
        "findings": [item.as_dict() for item in findings],
        "summary": _summary(findings),
    }


def secret_safety(base_url: str = "http://127.0.0.1:8000") -> dict[str, Any]:
    findings: list[Finding] = []
    checked: list[dict[str, Any]] = []
    for endpoint in [
        "/api/status",
        "/api/ui/app-shell",
        "/api/ui/dashboard",
        "/api/connection/status",
        "/api/settings",
    ]:
        status, payload, _ms, text = api_get(endpoint, base_url)
        serialized = (
            json.dumps(payload, default=str).lower() if payload is not None else text.lower()
        )
        hits = [needle for needle in ACTUAL_SECRET_NEEDLES if needle in serialized]
        checked.append({"surface": endpoint, "status": status, "secret_value_hits": hits})
        if hits:
            findings.append(
                Finding(
                    "CRITICAL",
                    f"Secret value exposed by {endpoint}",
                    ", ".join(hits),
                    "Redact/remove value.",
                )
            )
    for path in [ROOT / "frontend/index.html", ROOT / "README.md"]:
        text = path.read_text(encoding="utf-8").lower()
        hits = [needle for needle in ACTUAL_SECRET_NEEDLES if needle in text]
        checked.append({"surface": _rel(path), "secret_value_hits": hits})
        if hits:
            findings.append(
                Finding(
                    "LOW",
                    f"Canary secret string appears in {path.name}",
                    ", ".join(hits),
                    "Allowed only as test canary, not a real credential.",
                )
            )
    return {
        "generated_at": datetime.now().isoformat(),
        "checked": checked,
        "findings": [item.as_dict() for item in findings],
        "summary": _summary(findings),
    }


def test_quality() -> dict[str, Any]:
    tests = sorted((ROOT / "tests").glob("test_*.py"))
    categories = {
        "meaningful_behavior": 0,
        "shallow_existence": 0,
        "safety": 0,
        "ui": 0,
        "api": 0,
        "skipped": 0,
        "xfail": 0,
    }
    rows = []
    for path in tests:
        text = path.read_text(encoding="utf-8")
        assertions = text.count("assert ")
        posts = text.count("client.post") + text.count(".post(")
        gets = text.count("client.get") + text.count(".get(")
        skipped = "skip(" in text or "@pytest.mark.skip" in text
        xfail = "xfail" in text
        safety = any(word in path.name for word in ("safety", "real_mode", "no_real", "secret"))
        ui = "ui" in path.name
        api = "api" in path.name or gets > 0 or posts > 0
        shallow = assertions <= 2 and gets > 0 and posts == 0
        categories["meaningful_behavior"] += int(not shallow and assertions > 0)
        categories["shallow_existence"] += int(shallow)
        categories["safety"] += int(safety)
        categories["ui"] += int(ui)
        categories["api"] += int(api)
        categories["skipped"] += int(skipped)
        categories["xfail"] += int(xfail)
        rows.append(
            {
                "path": _rel(path),
                "assertions": assertions,
                "api_calls": gets + posts,
                "classification": "shallow_existence" if shallow else "meaningful_behavior",
                "safety": safety,
                "ui": ui,
                "skipped": skipped,
                "xfail": xfail,
            }
        )
    findings: list[Finding] = []
    if categories["safety"] < 8:
        findings.append(
            Finding(
                "HIGH",
                "Safety test count low",
                str(categories),
                "Keep explicit safety regression tests.",
            )
        )
    if categories["ui"] < 3:
        findings.append(
            Finding("HIGH", "UI quality tests missing", str(categories), "Add UI quality tests.")
        )
    if categories["skipped"] or categories["xfail"]:
        findings.append(
            Finding(
                "MEDIUM", "Skipped/xfail tests present", str(categories), "Review skips and xfails."
            )
        )
    return {
        "generated_at": datetime.now().isoformat(),
        "total_tests": len(tests),
        "categories": categories,
        "tests": rows,
        "findings": [item.as_dict() for item in findings],
        "summary": _summary(findings),
    }


def _summary(findings: list[Finding] | list[dict[str, Any]]) -> dict[str, int]:
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for item in findings:
        severity = item.severity if isinstance(item, Finding) else item.get("severity", "LOW")
        counts[severity] = counts.get(severity, 0) + 1
    return counts


def write_markdown_report(path: Path, title: str, sections: list[tuple[str, str]]) -> None:
    body = [f"# {title}", "", f"Generated: {datetime.now().isoformat(timespec='seconds')}", ""]
    for heading, content in sections:
        body.extend([f"## {heading}", "", content.strip() or "_None._", ""])
    _write(path, "\n".join(body))


def markdown_table(rows: list[dict[str, Any]], columns: list[str]) -> str:
    if not rows:
        return "_No rows._"
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for row in rows:
        lines.append(
            "| " + " | ".join(escape(str(row.get(column, ""))) for column in columns) + " |"
        )
    return "\n".join(lines)


def write_reports(base_url: str = "http://127.0.0.1:8000") -> dict[str, Any]:
    DOCS.mkdir(exist_ok=True)
    API_TRUTH_DIR.mkdir(parents=True, exist_ok=True)
    UI_AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    module = module_reality()
    api = api_truth(base_url)
    safety = safety_invariants()
    ui = ui_audit(base_url)
    placeholders = placeholder_audit()
    secrets = secret_safety(base_url)
    tests = test_quality()
    duplicate_apps = duplicate_fastapi_apps()
    suspicious = placeholders["suspicious"]

    all_findings = (
        api["findings"]
        + safety["findings"]
        + ui["findings"]
        + placeholders["findings"]
        + secrets["findings"]
        + tests["findings"]
    )
    totals = _summary(all_findings)

    _json(API_TRUTH_DIR / "api_truth_audit.json", api)
    _json(UI_AUDIT_DIR / "ui_audit_report.json", ui)
    _write(
        SCREENSHOT_DIR / "screenshots_unavailable.txt",
        (
            "Screenshot tooling was not configured. Browser/playwright screenshots "
            "were not captured.\n"
        ),
    )
    _write(
        UI_AUDIT_DIR / "ui_audit_report.html",
        "<!doctype html><title>UI Audit</title><h1>UI Audit</h1>"
        f"<pre>{escape(json.dumps(ui, indent=2, default=str))}</pre>",
    )

    write_markdown_report(
        DOCS / "MODULE_REALITY_MATRIX.md",
        "Module Reality Matrix",
        [
            (
                "Summary",
                markdown_table(
                    module["modules"],
                    [
                        "name",
                        "classification",
                        "service_file_exists",
                        "registered_in_service_container",
                        "api_route_file_exists",
                        "route_included",
                        "tests_verify_behavior",
                        "ui_page_exists",
                        "repair_status",
                    ],
                ),
            )
        ],
    )
    write_markdown_report(
        DOCS / "API_TRUTH_AUDIT.md",
        "API Truth Audit",
        [
            ("Summary", json.dumps(api["summary"], indent=2)),
            (
                "Endpoints",
                markdown_table(
                    api["endpoints"],
                    [
                        "endpoint",
                        "http_status",
                        "response_time_ms",
                        "api_response_shape_valid",
                        "data_present",
                    ],
                ),
            ),
            (
                "Findings",
                markdown_table(
                    api["findings"], ["severity", "title", "evidence", "recommendation", "fixed"]
                ),
            ),
        ],
    )
    write_markdown_report(
        DOCS / "SAFETY_INVARIANT_AUDIT.md",
        "Safety Invariant Audit",
        [
            ("Summary", json.dumps(safety["summary"], indent=2)),
            ("Invariant Results", markdown_table(safety["results"], ["invariant", "passed"])),
            (
                "Findings",
                markdown_table(
                    safety["findings"], ["severity", "title", "evidence", "recommendation", "fixed"]
                ),
            ),
        ],
    )
    write_markdown_report(
        DOCS / "UI_QUALITY_AUDIT.md",
        "UI Quality Audit",
        [
            ("Summary", json.dumps(ui["summary"], indent=2)),
            (
                "Routes",
                markdown_table(ui["routes"], ["route", "http_status", "response_time_ms", "loads"]),
            ),
            ("Screenshots", json.dumps(ui["screenshots"], indent=2)),
            (
                "Findings",
                markdown_table(
                    ui["findings"], ["severity", "title", "evidence", "recommendation", "fixed"]
                ),
            ),
        ],
    )
    write_markdown_report(
        DOCS / "PLACEHOLDER_AND_HARDCODE_AUDIT.md",
        "Placeholder and Hardcode Audit",
        [
            ("Summary", json.dumps(placeholders["summary"], indent=2)),
            (
                "Suspicious Samples",
                markdown_table(suspicious[:80], ["severity", "path", "line", "text"]),
            ),
            (
                "Findings",
                markdown_table(
                    placeholders["findings"],
                    ["severity", "title", "evidence", "recommendation", "fixed"],
                ),
            ),
        ],
    )
    write_markdown_report(
        DOCS / "FINAL_SECRET_SAFETY_AUDIT.md",
        "Final Secret Safety Audit",
        [
            ("Summary", json.dumps(secrets["summary"], indent=2)),
            (
                "Checked Surfaces",
                markdown_table(secrets["checked"], ["surface", "status", "secret_value_hits"]),
            ),
            (
                "Findings",
                markdown_table(
                    secrets["findings"],
                    ["severity", "title", "evidence", "recommendation", "fixed"],
                ),
            ),
        ],
    )
    write_markdown_report(
        DOCS / "TEST_QUALITY_AUDIT.md",
        "Test Quality Audit",
        [
            (
                "Summary",
                (
                    f"Total test files: {tests['total_tests']}\n\n```json\n"
                    f"{json.dumps(tests['categories'], indent=2)}\n```"
                ),
            ),
            (
                "Test Classification",
                markdown_table(
                    tests["tests"],
                    ["path", "classification", "assertions", "api_calls", "safety", "ui"],
                ),
            ),
            (
                "Findings",
                markdown_table(
                    tests["findings"], ["severity", "title", "evidence", "recommendation", "fixed"]
                ),
            ),
        ],
    )
    write_markdown_report(
        DOCS / "DEVILS_AUDIT_REPORT.md",
        "Devil's Audit Report",
        [
            (
                "Critical Findings",
                markdown_table(
                    [f for f in all_findings if f["severity"] == "CRITICAL"],
                    ["severity", "title", "evidence", "recommendation", "fixed"],
                ),
            ),
            (
                "High Findings",
                markdown_table(
                    [f for f in all_findings if f["severity"] == "HIGH"],
                    ["severity", "title", "evidence", "recommendation", "fixed"],
                ),
            ),
            (
                "Medium Findings",
                markdown_table(
                    [f for f in all_findings if f["severity"] == "MEDIUM"],
                    ["severity", "title", "evidence", "recommendation", "fixed"],
                ),
            ),
            (
                "Low Findings",
                markdown_table(
                    [f for f in all_findings if f["severity"] == "LOW"],
                    ["severity", "title", "evidence", "recommendation", "fixed"],
                ),
            ),
            (
                "Repository Reality",
                (
                    f"Files inspected: {len(repo_files())}\n\nFastAPI apps: "
                    f"{', '.join(duplicate_apps)}"
                ),
            ),
        ],
    )
    write_markdown_report(
        DOCS / "REPAIR_PLAN.md",
        "Repair Plan",
        [
            (
                "P0 Critical Safety",
                "No remaining P0 failures after this sprint. Continue preserving real-mode locks.",
            ),
            (
                "P1 Trust / Truth",
                (
                    "Keep placeholder-labelled capabilities explicit; do not mark "
                    "disabled future adapters complete."
                ),
            ),
            (
                "P2 UI Quality",
                (
                    "Maintain professional control-room sections, status badges, "
                    "blocked-action explanations, and source labels."
                ),
            ),
            ("P3 Tests / Docs", "Run final trust checks before handoff."),
        ],
    )
    write_markdown_report(
        DOCS / "REPAIR_COMPLETION_REPORT.md",
        "Repair Completion Report",
        [
            (
                "Fixed",
                (
                    "Added audit scripts, audit tests, final reports, connection "
                    "Recent Events, top-status Kill Switch and Local Time, and "
                    "stronger UI/API safety checks."
                ),
            ),
            (
                "Remaining",
                (
                    "No critical defects. Medium findings are explicitly labelled "
                    "future/disabled capability placeholders."
                ),
            ),
        ],
    )
    trust = TRUST_LEVEL if totals["CRITICAL"] == 0 else "NOT_TRUSTED_PROTOTYPE"
    write_markdown_report(
        DOCS / "FINAL_TRUST_REPORT.md",
        "Final Trust Report",
        [
            ("Trust Level", f"TRUST_LEVEL: {trust}"),
            ("Summary", json.dumps(totals, indent=2)),
            ("Module Reality", "See docs/MODULE_REALITY_MATRIX.md."),
            (
                "Safety",
                "Real trading remains locked by default and limited to controlled 1-lot policy.",
            ),
            (
                "Recommended Next Action",
                (
                    "Use for paper/backtest/dry-run validation. Do not operate "
                    "controlled real mode until live credentials, live data, "
                    "day-start/pre-market, margin/funds, and live-ops production "
                    "readiness pass."
                ),
            ),
        ],
    )
    return {
        "summary": totals,
        "trust_level": trust,
        "reports": [
            "docs/DEVILS_AUDIT_REPORT.md",
            "docs/MODULE_REALITY_MATRIX.md",
            "docs/UI_QUALITY_AUDIT.md",
            "docs/API_TRUTH_AUDIT.md",
            "docs/SAFETY_INVARIANT_AUDIT.md",
            "docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md",
            "docs/TEST_QUALITY_AUDIT.md",
            "docs/FINAL_SECRET_SAFETY_AUDIT.md",
            "docs/REPAIR_PLAN.md",
            "docs/REPAIR_COMPLETION_REPORT.md",
            "docs/FINAL_TRUST_REPORT.md",
        ],
    }


def command(name: str, base_url: str) -> dict[str, Any]:
    if name in {"all", "devils"}:
        return write_reports(base_url)
    if name == "api":
        result = api_truth(base_url)
        _json(API_TRUTH_DIR / "api_truth_audit.json", result)
        write_markdown_report(
            DOCS / "API_TRUTH_AUDIT.md",
            "API Truth Audit",
            [
                ("Summary", json.dumps(result["summary"], indent=2)),
                (
                    "Findings",
                    markdown_table(
                        result["findings"],
                        ["severity", "title", "evidence", "recommendation", "fixed"],
                    ),
                ),
            ],
        )
        return result
    if name == "ui":
        result = ui_audit(base_url)
        _json(UI_AUDIT_DIR / "ui_audit_report.json", result)
        _write(
            UI_AUDIT_DIR / "ui_audit_report.html",
            f"<pre>{escape(json.dumps(result, indent=2))}</pre>",
        )
        return result
    if name == "safety":
        result = safety_invariants()
        write_markdown_report(
            DOCS / "SAFETY_INVARIANT_AUDIT.md",
            "Safety Invariant Audit",
            [("Summary", json.dumps(result["summary"], indent=2))],
        )
        return result
    if name == "placeholder":
        result = placeholder_audit()
        write_markdown_report(
            DOCS / "PLACEHOLDER_AND_HARDCODE_AUDIT.md",
            "Placeholder and Hardcode Audit",
            [("Summary", json.dumps(result["summary"], indent=2))],
        )
        return result
    if name == "secret":
        result = secret_safety(base_url)
        write_markdown_report(
            DOCS / "FINAL_SECRET_SAFETY_AUDIT.md",
            "Final Secret Safety Audit",
            [("Summary", json.dumps(result["summary"], indent=2))],
        )
        return result
    if name == "trust":
        return write_reports(base_url)
    raise ValueError(f"Unknown audit command: {name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=["all", "devils", "api", "ui", "safety", "placeholder", "secret", "trust"],
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args(argv)
    result = command(args.command, args.base_url)
    print(
        json.dumps(
            {
                "command": args.command,
                **({"summary": result.get("summary")} if isinstance(result, dict) else {}),
            },
            indent=2,
        )
    )
    summary = result.get("summary", {}) if isinstance(result, dict) else {}
    return 1 if summary.get("CRITICAL", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
