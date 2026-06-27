"""The only Tradeplus Pro backend server entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Final

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from app.settings import get_settings
from backend.api.routes import (
    backtesting_router,
    broker_execution_router,
    connection_router,
    data_health_router,
    health_router,
    kite_router,
    live_ops_router,
    market_behaviour_router,
    market_data_router,
    modules_router,
    paper_router,
    real_mode_router,
    safety_router,
    schema_router,
    settings_router,
    status_router,
    trade_strategy_router,
    ui_state_router,
)
from backend.core.app_context import AppContext
from backend.core.constants import RELEASE_CANDIDATE_VERSION

settings = get_settings()
FRONTEND_INDEX: Final[Path] = Path(__file__).resolve().parents[1] / "frontend" / "index.html"
app_context = AppContext(settings)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    application.state.app_context = app_context
    application.state.services = app_context.services
    app_context.startup()
    yield
    app_context.shutdown()


app = FastAPI(
    title=settings.app_name,
    version=RELEASE_CANDIDATE_VERSION,
    description=(
        "Phase 14 release candidate for controlled 1-lot local trading operations."
    ),
    lifespan=lifespan,
)
app.state.app_context = app_context
app.state.services = app_context.services

app.include_router(health_router)
app.include_router(backtesting_router)
app.include_router(broker_execution_router)
app.include_router(connection_router)
app.include_router(kite_router)
app.include_router(live_ops_router)
app.include_router(market_behaviour_router)
app.include_router(market_data_router)
app.include_router(data_health_router)
app.include_router(status_router)
app.include_router(trade_strategy_router)
app.include_router(modules_router)
app.include_router(paper_router)
app.include_router(real_mode_router)
app.include_router(settings_router)
app.include_router(safety_router)
app.include_router(schema_router)
app.include_router(ui_state_router)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(FRONTEND_INDEX)


@app.get("/{frontend_path:path}", include_in_schema=False)
def spa_fallback(frontend_path: str) -> FileResponse:
    first_segment = frontend_path.split("/", 1)[0]
    if first_segment in {"api", "kite", "health"}:
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(FRONTEND_INDEX)
