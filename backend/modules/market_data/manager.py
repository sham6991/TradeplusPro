"""Central Phase 4 market-data pipeline and observability manager."""

from __future__ import annotations

import time
from datetime import datetime
from threading import Event, Thread
from typing import Any, cast

from app.settings import Settings
from backend.contracts.market_data import (
    BacklogState,
    ConnectionHealthState,
    DataHealthSnapshot,
    DataQualitySummary,
    FreshnessStatus,
    FreshnessSummary,
    GapType,
    InstrumentDataHealth,
    MarketDataConnectionHealth,
    MarketDataQualityLabel,
    MarketDataReadiness,
    MarketDataSourceMode,
    MarketDataStatus,
    ReplayTickRequest,
    WebSocketStatus,
)
from backend.contracts.subscriptions import (
    RegisterSubscriptionRequest,
    SubscriptionMode,
    SubscriptionRecord,
    SubscriptionStatus,
)
from backend.core.audit import AuditService
from backend.core.enums import DataQualityStatus
from backend.core.time_utils import utc_now
from backend.modules.connection.service import ConnectionService
from backend.modules.connection.websocket import MarketTickerClient
from backend.modules.market_data.backlog import BacklogMonitor
from backend.modules.market_data.candle_builder import CandleBuilder
from backend.modules.market_data.candle_store import CandleStore
from backend.modules.market_data.exceptions import MarketDataUnavailableError
from backend.modules.market_data.freshness import SmartFreshnessEngine
from backend.modules.market_data.gap_detection import DataGapDetector
from backend.modules.market_data.latency import LatencyMonitor
from backend.modules.market_data.latest_tick_store import LatestTickStore
from backend.modules.market_data.quality import MarketDataQualityScorer
from backend.modules.market_data.queues import MarketDataQueues, QueuedTick
from backend.modules.market_data.reconnect import MarketDataReconnectManager
from backend.modules.market_data.replay import ReplayTickEngine
from backend.modules.market_data.subscriptions import SubscriptionManager
from backend.modules.market_data.tick_normalizer import TickNormalizer
from backend.modules.market_data.warmup import WarmupDataService


class MarketDataManager:
    def __init__(
        self,
        settings: Settings,
        connection_service: ConnectionService,
        audit_service: AuditService,
    ) -> None:
        self.settings = settings
        self.connection_service = connection_service
        self.audit = audit_service
        self.subscriptions = SubscriptionManager()
        self.latest_ticks = LatestTickStore()
        self.candles = CandleStore(settings.candle_retention_count_per_instrument)
        self.candle_builder = CandleBuilder(self.candles)
        self.normalizer = TickNormalizer()
        self.freshness = SmartFreshnessEngine()
        self.quality = MarketDataQualityScorer()
        self.latency = LatencyMonitor()
        self.queues = MarketDataQueues(
            critical_size=settings.critical_queue_max_size,
            candle_size=settings.candle_queue_max_size,
            ui_size=settings.ui_queue_max_size,
            audit_size=settings.audit_queue_max_size,
        )
        self.backlog = BacklogMonitor(self.queues)
        self.reconnect = MarketDataReconnectManager(self.subscriptions)
        self.gaps = DataGapDetector()
        self.warmup = WarmupDataService(self.candles)
        self.replay = ReplayTickEngine(self)
        self.source_mode = MarketDataSourceMode.DISABLED
        self._sequence = 0
        self._ticker: MarketTickerClient | None = None
        self._worker_stop = Event()
        self._worker = Thread(
            target=self._analytical_worker,
            name="tradeplus-market-data-candles",
            daemon=True,
        )
        self._worker.start()

    def register_subscription(self, request: RegisterSubscriptionRequest) -> SubscriptionRecord:
        instrument = self.connection_service.manager.lookup_instrument_by_token(
            request.instrument_token
        )
        instrument_status = self.connection_service.manager.instruments.status()
        if instrument_status.row_count and instrument is None:
            raise MarketDataUnavailableError(
                "Instrument token is not present in the cached instrument master"
            )
        if instrument is not None and (
            instrument.tradingsymbol.upper() != request.tradingsymbol.upper()
            or instrument.exchange.upper() != request.exchange.upper()
        ):
            raise MarketDataUnavailableError(
                "Subscription identity does not match the instrument master"
            )
        record = SubscriptionRecord(
            instrument_token=request.instrument_token,
            tradingsymbol=request.tradingsymbol,
            exchange=request.exchange,
            segment=request.segment or (instrument.segment if instrument else None),
            instrument_type=request.instrument_type
            or (instrument.instrument_type if instrument else None),
            role=request.role,
            mode=cast(SubscriptionMode, request.mode),
            source_mode=self.source_mode,
        )
        saved = self.subscriptions.register_subscription(record)
        self._event(
            "MARKET_DATA_SUBSCRIPTION_REGISTERED",
            "Explicit market-data subscription registered.",
            {"instrument_token": saved.instrument_token, "role": saved.role.value},
        )
        return saved

    def unregister_subscription(self, token: int) -> SubscriptionRecord:
        ticker = self._ticker
        if ticker and ticker.connected:
            ticker.unsubscribe([token])
        return self.subscriptions.mark_unsubscribed(token)

    def start_live(self) -> MarketDataStatus:
        permissions = self.connection_service.get_permission_matrix()
        if not permissions.session_valid or not permissions.ticker_client_available:
            raise MarketDataUnavailableError("Valid Zerodha session and ticker client required")
        if not permissions.instrument_master_available:
            raise MarketDataUnavailableError("Instrument master must be loaded")
        if not self.subscriptions.list_subscriptions():
            raise MarketDataUnavailableError("At least one explicit subscription is required")
        ticker = self.connection_service.manager.get_ticker_client()
        required_methods = ("start", "stop", "subscribe", "unsubscribe", "set_mode")
        if not all(hasattr(ticker, method) for method in required_methods):
            raise MarketDataUnavailableError("Module 7 ticker client is not streaming-capable")
        self._ticker = cast(MarketTickerClient, ticker)
        self.source_mode = MarketDataSourceMode.LIVE_ZERODHA
        self.reconnect.mark_connecting()
        self._ticker.start(
            self._on_live_ticks,
            on_connect=self._on_connect,
            on_close=self._on_close,
            on_error=self._on_error,
        )
        return self.get_status()

    def apply_subscriptions(self) -> dict[str, list[int]]:
        ticker = self._ticker
        if ticker is None or not ticker.connected:
            raise MarketDataUnavailableError("Live WebSocket is not connected")
        grouped = self.subscriptions.build_zerodha_subscribe_request()
        tokens = [token for mode_tokens in grouped.values() for token in mode_tokens]
        if len(tokens) > 3000:
            raise MarketDataUnavailableError("Kite subscription limit of 3000 exceeded")
        if tokens:
            ticker.subscribe(tokens)
        result: dict[str, list[int]] = {}
        for mode, mode_tokens in grouped.items():
            if mode_tokens:
                ticker.set_mode(mode.value, mode_tokens)
                result[mode.value] = mode_tokens
                for token in mode_tokens:
                    self.subscriptions.mark_subscribed(token)
                    self.subscriptions.update_subscription_mode(token, mode)
        return result

    def stop(self) -> None:
        if self._ticker:
            self._ticker.stop()
        self.replay.stop()
        self.source_mode = MarketDataSourceMode.DISABLED
        self.reconnect.mark_disconnected()

    def shutdown(self) -> None:
        self.stop()
        self._worker_stop.set()
        self._worker.join(timeout=2)

    def start_replay(self) -> MarketDataStatus:
        if self.settings.environment.casefold() not in {"development", "test"}:
            raise MarketDataUnavailableError("Replay mode is development/test only")
        if self.settings.real_trading_enabled or self.settings.allow_real_mode_replay_ticks:
            raise MarketDataUnavailableError("Replay ticks are forbidden in real mode")
        self.stop()
        self.source_mode = MarketDataSourceMode.FAKE_REPLAY
        self.replay.start()
        self.reconnect.mark_connected()
        self._event("MARKET_DATA_REPLAY_STARTED", "Fake replay market data started.")
        return self.get_status()

    def stop_replay(self) -> MarketDataStatus:
        self.replay.stop()
        self.source_mode = MarketDataSourceMode.DISABLED
        self.reconnect.mark_disconnected()
        return self.get_status()

    def inject_replay_tick(self, request: ReplayTickRequest) -> int:
        count = self.replay.inject(request)
        self.process_pending()
        return count

    def ingest_replay_packets(self, packets: list[dict[str, Any]]) -> int:
        return self.on_ticks(packets, source_mode=MarketDataSourceMode.FAKE_REPLAY)

    def on_ticks(
        self,
        packets: list[dict[str, Any]],
        *,
        source_mode: MarketDataSourceMode | None = None,
    ) -> int:
        started = time.perf_counter()
        received = utc_now()
        mode = source_mode or self.source_mode
        accepted = 0
        for raw in packets:
            token_value = raw.get("instrument_token")
            if token_value is None:
                continue
            token = int(token_value)
            subscription = self.subscriptions.get_subscription(token)
            if subscription is None:
                continue
            self._sequence += 1
            tick = self.normalizer.normalize(
                raw,
                subscription,
                received,
                source_mode=mode,
                sequence_number=self._sequence,
            )
            store_started = time.perf_counter()
            if not self.latest_ticks.update_tick(tick):
                continue
            self.latency.record(
                "latest_store_update_ms",
                (time.perf_counter() - store_started) * 1000,
            )
            self.subscriptions.mark_active(token, received)
            freshness = self.freshness.classify(
                tick,
                self.subscriptions.get_subscription(token) or subscription,
                now=received,
                websocket_connected=self.reconnect.websocket_status is WebSocketStatus.CONNECTED,
            )
            score, _, reasons = self.quality.score(
                tick,
                self.subscriptions.get_subscription(token) or subscription,
                freshness=freshness,
                websocket_connected=True,
                backlog=self.backlog.state(),
            )
            tick = tick.model_copy(
                update={
                    "freshness_status": freshness,
                    "quality_score": score,
                    "quality_note": tick.quality_note or "; ".join(reasons) or None,
                }
            )
            self.latest_ticks.update_tick(tick)
            self.subscriptions.update_last_tick(
                token,
                received,
                freshness=freshness,
                quality_score=score,
                source_mode=mode,
            )
            self.queues.candle_tick_queue.offer(QueuedTick(tick=tick, enqueued_at=received))
            if tick.exchange_timestamp:
                self.latency.record(
                    "exchange_to_local_latency_ms",
                    max(
                        0.0,
                        (received - tick.exchange_timestamp).total_seconds() * 1000,
                    ),
                )
            self.reconnect.mark_fresh_tick()
            accepted += 1
        self.latency.record(
            "websocket_callback_processing_ms",
            (time.perf_counter() - started) * 1000,
        )
        return accepted

    def process_pending(self, *, limit: int | None = None) -> int:
        processed = 0
        while limit is None or processed < limit:
            queued = self.queues.candle_tick_queue.poll()
            if queued is None:
                break
            started = time.perf_counter()
            self.candle_builder.process_tick(queued.tick)
            now = utc_now()
            lag = max(0.0, (now - queued.enqueued_at).total_seconds() * 1000)
            self.backlog.candle_queue_lag = lag
            self.latency.record("queue_lag_ms", lag)
            self.latency.record(
                "candle_builder_lag_ms",
                (time.perf_counter() - started) * 1000,
            )
            processed += 1
        return processed

    def instrument_health(self, *, now: datetime | None = None) -> list[InstrumentDataHealth]:
        reference = now or utc_now()
        subscriptions = self.subscriptions.list_subscriptions()
        gap_map = self.gaps.detect(subscriptions, self.latest_ticks, now=reference)
        result: list[InstrumentDataHealth] = []
        for record in subscriptions:
            tick = self.latest_ticks.get_latest_tick(record.instrument_token)
            freshness = self.freshness.classify(
                tick,
                record,
                now=reference,
                websocket_connected=self.reconnect.websocket_status is WebSocketStatus.CONNECTED,
            )
            latest_candle = self.candles.get_latest_candle(record.instrument_token, "1m")
            score, label, reasons = self.quality.score(
                tick,
                record,
                freshness=freshness,
                websocket_connected=self.reconnect.websocket_status is WebSocketStatus.CONNECTED,
                backlog=self.backlog.state(),
                gap=gap_map.get(record.instrument_token, GapType.NO_GAP),
                candle_quality=latest_candle.candle_quality if latest_candle else None,
            )
            tick_age = self.latest_ticks.get_tick_age(record.instrument_token, now=reference)
            exchange_age = (
                max(0.0, (reference - tick.exchange_timestamp).total_seconds())
                if tick and tick.exchange_timestamp
                else None
            )
            result.append(
                InstrumentDataHealth(
                    instrument_token=record.instrument_token,
                    tradingsymbol=record.tradingsymbol,
                    role=record.role.value,
                    mode=record.mode.value,
                    last_tick_age_ms=tick_age * 1000 if tick_age is not None else None,
                    exchange_timestamp_age_ms=(
                        exchange_age * 1000 if exchange_age is not None else None
                    ),
                    freshness_status=freshness,
                    data_quality_score=score,
                    quality_label=label,
                    latest_price=tick.last_price if tick else None,
                    spread=tick.spread if tick else None,
                    spread_percent=tick.spread_percent if tick else None,
                    depth_available=bool(tick and tick.depth),
                    candle_quality=(latest_candle.candle_quality.value if latest_candle else None),
                    gap_status=gap_map.get(record.instrument_token, GapType.NO_GAP),
                    can_use_for_future_entry=score >= 85
                    and freshness
                    in {
                        FreshnessStatus.LIVE_FRESH,
                        FreshnessStatus.LIVE_ACCEPTABLE,
                        FreshnessStatus.INSTRUMENT_ILLIQUID_BUT_DEPTH_ALIVE,
                    },
                    can_use_for_future_exit=score >= 70,
                    warnings=reasons,
                )
            )
        return result

    def readiness(self) -> MarketDataReadiness:
        permissions = self.connection_service.get_permission_matrix()
        required_ready, missing = self.subscriptions.validate_required_subscriptions()
        health = self.instrument_health()
        quality_ready = bool(health) and all(item.data_quality_score >= 85 for item in health)
        backlog_safe = self.backlog.state() not in {
            BacklogState.SERIOUS_BACKLOG,
            BacklogState.CRITICAL_BACKLOG,
            BacklogState.DATA_UNSAFE,
        }
        data_ready = required_ready and quality_ready and backlog_safe
        reasons = list(missing)
        if not health:
            reasons.append("No latest market data is available.")
        if not quality_ready and health:
            reasons.append("One or more instruments are below quality score 85.")
        if not backlog_safe:
            reasons.append("Analytical queue backlog is unsafe.")
        return MarketDataReadiness(
            can_start_live_data=permissions.session_valid
            and permissions.instrument_master_available,
            can_subscribe=permissions.session_valid and permissions.ticker_client_available,
            can_use_for_market_behaviour=data_ready,
            can_use_for_trade_strategy=False,
            can_use_for_broker_execution=False,
            can_use_for_paper_live=data_ready,
            can_use_for_real_trading=False,
            block_reasons=reasons
            + [
                "Trade strategy is not implemented.",
                "Trade Strategy and real Broker Execution remain locked.",
                "Real trading remains locked in Phase 5.",
            ],
            warnings=["Market-data readiness is observational and cannot authorize a trade."],
        )

    def get_status(self) -> MarketDataStatus:
        health = self.instrument_health()
        scores = [item.data_quality_score for item in health]
        average = sum(scores) / len(scores) if scores else 0
        freshness_counts: dict[str, int] = {}
        label_counts: dict[str, int] = {}
        for item in health:
            freshness_counts[item.freshness_status.value] = (
                freshness_counts.get(item.freshness_status.value, 0) + 1
            )
            label_counts[item.quality_label.value] = (
                label_counts.get(item.quality_label.value, 0) + 1
            )
        backlog = self.backlog.snapshot()
        readiness = self.readiness()
        connected = self.reconnect.websocket_status is WebSocketStatus.CONNECTED
        last_tick = max(
            (
                tick.local_received_timestamp
                for tick in self.latest_ticks.get_all_latest_ticks()
                if tick.local_received_timestamp
            ),
            default=None,
        )
        connection_state = self.reconnect.connection_state
        if (
            connected
            and health
            and any(
                item.freshness_status
                in {
                    FreshnessStatus.LIVE_STALE_UNEXPECTED,
                    FreshnessStatus.DATA_UNSAFE,
                }
                for item in health
            )
        ):
            connection_state = ConnectionHealthState.CONNECTED_BUT_STALE
        data_status = (
            DataQualityStatus.GOOD
            if average >= 85
            else DataQualityStatus.USABLE_WITH_CAUTION
            if average >= 70
            else DataQualityStatus.WEAK
            if average >= 50
            else DataQualityStatus.UNSAFE
            if health
            else DataQualityStatus.UNAVAILABLE
        )
        return MarketDataStatus(
            data_status=data_status,
            data_quality_score=average,
            source_mode=self.source_mode,
            websocket_status=self.reconnect.websocket_status,
            connection_health=MarketDataConnectionHealth(
                state=connection_state,
                zerodha_websocket_connected=connected
                and self.source_mode is MarketDataSourceMode.LIVE_ZERODHA,
                zerodha_rest_reachable=self.connection_service.get_permission_matrix().session_valid,
                last_tick_time=last_tick,
                reconnect_attempts=self.reconnect.reconnect_attempts,
                queue_lag=backlog.candle_queue_lag,
                processing_lag=self.latency.snapshot().websocket_callback_processing_ms,
                data_stale_seconds=(
                    max(0.0, (utc_now() - last_tick).total_seconds()) if last_tick else None
                ),
            ),
            subscription_count=len(self.subscriptions.list_subscriptions()),
            active_subscription_count=sum(
                record.subscription_status is SubscriptionStatus.ACTIVE
                for record in self.subscriptions.list_subscriptions()
            ),
            latest_tick_count=self.latest_ticks.count(),
            candle_count=self.candles.count(),
            freshness_summary=FreshnessSummary(
                session_state=self.freshness.session_state(utc_now()),
                counts=freshness_counts,
                stale_tokens=[
                    item.instrument_token
                    for item in health
                    if item.freshness_status
                    in {
                        FreshnessStatus.LIVE_STALE_UNEXPECTED,
                        FreshnessStatus.DATA_UNSAFE,
                    }
                ],
            ),
            data_quality_summary=DataQualitySummary(
                average_score=average,
                labels=label_counts,
                unsafe_tokens=[
                    item.instrument_token
                    for item in health
                    if item.quality_label
                    in {
                        MarketDataQualityLabel.UNSAFE,
                        MarketDataQualityLabel.UNAVAILABLE,
                    }
                ],
            ),
            backlog_state=backlog.backlog_state,
            latency_summary=self.latency.snapshot(),
            warmup_status=self.warmup.status,
            new_entries_allowed=readiness.can_use_for_paper_live,
            new_entries_blocked=not readiness.can_use_for_paper_live,
            block_reasons=readiness.block_reasons,
            message=(
                "Phase 4 market-data engine feeds Phase 5 paper simulation; "
                "real trading remains locked."
            ),
        )

    def data_health(self) -> DataHealthSnapshot:
        return DataHealthSnapshot(
            status=self.get_status(),
            readiness=self.readiness(),
            instruments=self.instrument_health(),
            subscriptions=[
                record.model_dump(mode="json") for record in self.subscriptions.list_subscriptions()
            ],
        )

    def _on_connect(self) -> None:
        self.reconnect.mark_connected()
        try:
            self.apply_subscriptions()
        except MarketDataUnavailableError:
            self.reconnect.mark_reconnecting()

    def _analytical_worker(self) -> None:
        while not self._worker_stop.is_set():
            if self.process_pending(limit=100) == 0:
                self._worker_stop.wait(0.02)

    def _on_live_ticks(self, packets: list[dict[str, Any]]) -> None:
        self.on_ticks(packets)

    def _on_close(self) -> None:
        if self.source_mode is MarketDataSourceMode.LIVE_ZERODHA:
            self.reconnect.mark_reconnecting()

    def _on_error(self, message: str) -> None:
        self.reconnect.mark_reconnecting()
        self._event("MARKET_DATA_WEBSOCKET_ERROR", message)

    def _event(
        self,
        event_type: str,
        message: str,
        details: dict[str, object] | None = None,
    ) -> None:
        self.audit.record_event(
            module="market_data",
            event_type=event_type,
            message=message,
            details=details,
        )
