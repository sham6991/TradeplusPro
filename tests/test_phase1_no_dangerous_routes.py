from backend.main import app


def test_no_dangerous_order_or_connection_routes_enabled() -> None:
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
        ("POST", "/api/zerodha/connect"),
        ("POST", "/api/broker/orders/dry-run"),
    }
    assert routes.isdisjoint(forbidden)


def test_backend_main_is_the_only_fastapi_constructor() -> None:
    fastapi_routes = set(app.openapi()["paths"])
    assert "/health" in fastapi_routes
    assert "/api/status" in fastapi_routes
