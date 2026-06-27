"""Zerodha redirect callback; never displays or returns tokens."""

from html import escape

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from backend.api.dependencies import ServiceContainerDependency

router = APIRouter()


@router.get("/kite/callback", response_class=HTMLResponse)
def kite_callback(request: Request, container: ServiceContainerDependency) -> HTMLResponse:
    query = {key: value for key, value in request.query_params.items()}
    result = container.connection_service.manager.handle_callback(query)
    title = "Connection successful" if result.success else "Connection failed"
    color = "#22c55e" if result.success else "#ef4444"
    body = (
        "<!doctype html><html><head><title>Tradeplus Pro Zerodha</title></head>"
        "<body style='font-family:system-ui;background:#08111f;color:#e8eef8;padding:3rem'>"
        f"<h1 style='color:{color}'>{title}</h1>"
        f"<p>{escape(result.message)}</p>"
        "<p>No token or secret is displayed on this page.</p>"
        "</body></html>"
    )
    return HTMLResponse(body, status_code=200 if result.success else 400)
