from pathlib import Path

from backend.main import app


def test_no_order_routes_or_sdk_order_calls() -> None:
    routes = {
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    }
    forbidden = {
        ("POST", "/api/orders/place"),
        ("POST", "/api/orders/modify"),
        ("POST", "/api/orders/cancel"),
        ("POST", "/api/real/enable"),
    }
    assert routes.isdisjoint(forbidden)

    root = Path(__file__).resolve().parents[1]
    production = "\n".join(
        path.read_text(encoding="utf-8") for path in (root / "backend").rglob("*.py")
    )
    assert "kite.place_order(" not in production
    assert "kite.modify_order(" not in production
    assert "kite.cancel_order(" not in production
    assert ".client.place_order(" not in production
    assert ".client.modify_order(" not in production
    assert ".client.cancel_order(" not in production
    assert "KiteWebSocketClient(" not in "\n".join(
        path.read_text(encoding="utf-8")
        for path in (root / "backend" / "modules" / "market_data").rglob("*.py")
    )
    assert ".connect(" not in production
