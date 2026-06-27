"""Live/replay/sample/backtest adapters producing one canonical context."""

from __future__ import annotations

from datetime import datetime

from app.settings import Settings
from backend.contracts.backtesting import CanonicalCandle, HistoricalDecisionContext
from backend.contracts.candles import CanonicalMarketCandle
from backend.contracts.market_context import (
    MarketBehaviourSampleRequest,
    MarketContextSnapshot,
)
from backend.contracts.market_data import CanonicalTick
from backend.contracts.subscriptions import SubscriptionRole
from backend.core.enums import DataQualityStatus
from backend.core.time_utils import utc_now
from backend.modules.connection.service import ConnectionService
from backend.modules.market_behaviour.session_context import MarketSessionPhaseEngine
from backend.modules.market_data.service import MarketDataService


class MarketContextBuilder:
    def __init__(
        self,
        settings: Settings,
        market_data: MarketDataService,
        connection: ConnectionService,
    ) -> None:
        self.settings = settings
        self.market_data = market_data
        self.connection = connection
        self.session_engine = MarketSessionPhaseEngine()

    def from_current(self) -> MarketContextSnapshot:
        manager = self.market_data.manager
        now = utc_now()
        subscriptions = manager.subscriptions.list_subscriptions()
        by_role = {item.role: item for item in subscriptions}

        def tick(role: SubscriptionRole) -> CanonicalTick | None:
            record = by_role.get(role)
            return manager.latest_ticks.get_latest_tick(record.instrument_token) if record else None

        def candles(role: SubscriptionRole, timeframe: str) -> tuple[CanonicalCandle, ...]:
            record = by_role.get(role)
            if record is None:
                return ()
            return tuple(
                self._canonical_candle(item)
                for item in manager.candles.get_candles(record.instrument_token, timeframe, 100)
                if item.closed
            )

        status = manager.get_status()
        futures_tick = tick(SubscriptionRole.NIFTY_FUTURES_PRIMARY)
        futures_candles = candles(SubscriptionRole.NIFTY_FUTURES_PRIMARY, "1m")
        phase = self.session_engine.classify(now)
        source_mode = status.source_mode.value
        selected = tick(SubscriptionRole.SELECTED_CE) or tick(SubscriptionRole.SELECTED_PE)
        expiry = None
        if selected and selected.instrument_token:
            instrument = self.connection.manager.lookup_instrument_by_token(
                selected.instrument_token
            )
            expiry = instrument.expiry if instrument else None
        return MarketContextSnapshot(
            source_mode=source_mode,
            generated_at=now,
            session_phase=phase,
            market_open=phase.value not in {"PRE_MARKET", "MARKET_CLOSED", "WEEKEND", "HOLIDAY"},
            market_closed_reason=(
                phase.value
                if phase.value in {"PRE_MARKET", "MARKET_CLOSED", "WEEKEND", "HOLIDAY"}
                else None
            ),
            nifty_futures_latest=futures_tick,
            nifty_spot_latest=tick(SubscriptionRole.NIFTY_SPOT_CONFIRMATION),
            banknifty_latest=tick(SubscriptionRole.BANKNIFTY_CONFIRMATION),
            selected_ce_latest=tick(SubscriptionRole.SELECTED_CE),
            selected_pe_latest=tick(SubscriptionRole.SELECTED_PE),
            futures_1m_candles=futures_candles,
            futures_3m_candles=candles(SubscriptionRole.NIFTY_FUTURES_PRIMARY, "3m"),
            spot_1m_candles=candles(SubscriptionRole.NIFTY_SPOT_CONFIRMATION, "1m"),
            banknifty_1m_candles=candles(SubscriptionRole.BANKNIFTY_CONFIRMATION, "1m"),
            selected_ce_1m_candles=candles(SubscriptionRole.SELECTED_CE, "1m"),
            selected_pe_1m_candles=candles(SubscriptionRole.SELECTED_PE, "1m"),
            data_quality_score=status.data_quality_score,
            data_quality_summary={"score": status.data_quality_score},
            freshness_status=(
                futures_tick.freshness_status.value if futures_tick else "UNAVAILABLE"
            ),
            freshness_summary={
                "status": (futures_tick.freshness_status.value if futures_tick else "UNAVAILABLE")
            },
            candle_quality_summary=[item.candle_quality for item in futures_candles[-5:]],
            previous_day_high=None,
            previous_day_close=futures_tick.previous_close if futures_tick else None,
            current_day_open=futures_tick.day_open if futures_tick else None,
            vwap=(futures_tick.average_traded_price if futures_tick else None),
            selected_option_expiry=expiry,
            backlog_state=status.backlog_state.value,
            warnings=status.block_reasons,
        )

    def from_sample(self, request: MarketBehaviourSampleRequest) -> MarketContextSnapshot:
        candles = tuple(
            item
            for item in sorted(request.futures_candles, key=lambda item: item.timestamp)
            if item.timestamp <= request.evaluation_time
        )
        phase = self.session_engine.classify(request.evaluation_time)
        return MarketContextSnapshot(
            generated_at=request.evaluation_time,
            source_mode=request.source_mode,
            session_phase=phase,
            market_open=phase.value not in {"PRE_MARKET", "MARKET_CLOSED", "WEEKEND", "HOLIDAY"},
            market_closed_reason=(
                phase.value
                if phase.value in {"PRE_MARKET", "MARKET_CLOSED", "WEEKEND", "HOLIDAY"}
                else None
            ),
            futures_1m_candles=candles,
            spot_1m_candles=tuple(request.spot_candles),
            banknifty_1m_candles=tuple(request.banknifty_candles),
            selected_ce_1m_candles=tuple(request.selected_ce_candles),
            selected_pe_1m_candles=tuple(request.selected_pe_candles),
            data_quality_score=request.data_quality_score,
            freshness_status=request.freshness_status,
            candle_quality_summary=[item.candle_quality for item in candles[-5:]],
            data_quality_summary={"score": request.data_quality_score},
            freshness_summary={"status": request.freshness_status},
            previous_day_high=request.previous_day_high,
            previous_day_low=request.previous_day_low,
            previous_day_close=request.previous_day_close,
            current_day_open=candles[0].open if candles else None,
            vwap=request.vwap,
            breadth_snapshot=request.breadth,
            sector_snapshot=request.sectors,
            event_risk_level=request.event_risk_level,
            event_name=request.event_name,
            selected_option_expiry=request.selected_option_expiry,
            backlog_state=request.backlog_state,
        )

    def from_historical(self, context: HistoricalDecisionContext) -> MarketContextSnapshot:
        phase = self.session_engine.classify(context.decision_time)
        return MarketContextSnapshot(
            generated_at=context.decision_time,
            source_mode="BACKTEST",
            session_phase=phase,
            market_open=phase.value not in {"PRE_MARKET", "MARKET_CLOSED", "WEEKEND", "HOLIDAY"},
            market_closed_reason=(
                phase.value
                if phase.value in {"PRE_MARKET", "MARKET_CLOSED", "WEEKEND", "HOLIDAY"}
                else None
            ),
            futures_1m_candles=self._visible(
                context.visible_futures_history, context.decision_time
            ),
            spot_1m_candles=self._visible(context.visible_spot_history, context.decision_time),
            banknifty_1m_candles=self._visible(
                context.visible_banknifty_history, context.decision_time
            ),
            selected_ce_1m_candles=self._visible(
                context.visible_selected_ce_history, context.decision_time
            ),
            selected_pe_1m_candles=self._visible(
                context.visible_selected_pe_history, context.decision_time
            ),
            data_quality_summary={"score": context.context_quality},
            freshness_summary={"status": "HISTORICAL_VISIBLE_AT_T"},
            data_quality_score=context.context_quality,
            freshness_status="HISTORICAL_VISIBLE_AT_T",
            backtest_reliability_score=context.context_quality,
            warnings=context.warnings,
        )

    @staticmethod
    def _visible(
        candles: tuple[CanonicalCandle, ...], decision_time: datetime
    ) -> tuple[CanonicalCandle, ...]:
        return tuple(candle for candle in candles if candle.timestamp <= decision_time)

    @staticmethod
    def _canonical_candle(candle: CanonicalMarketCandle) -> CanonicalCandle:
        return CanonicalCandle(
            timestamp=candle.candle_end_time,
            open=candle.open,
            high=candle.high,
            low=candle.low,
            close=candle.close,
            volume=candle.volume,
            oi=candle.oi,
            instrument_token=candle.instrument_token,
            tradingsymbol=candle.tradingsymbol,
            exchange=candle.exchange,
            segment=candle.segment,
            instrument_type=candle.instrument_type,
            timeframe=candle.timeframe,
            source=candle.source,
            data_quality=(
                DataQualityStatus.GOOD
                if candle.closed and not candle.data_gap_detected
                else DataQualityStatus.WEAK
            ),
            candle_quality=candle.candle_quality.value,
            is_repaired=candle.repaired,
            has_gap=candle.data_gap_detected,
            exchange_timestamp=candle.exchange_timestamp_end,
            local_received_timestamp=candle.local_build_time,
        )
