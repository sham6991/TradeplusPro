"""Canonical live/replay/backtest context adapters for Module 2."""

from __future__ import annotations

from app.settings import Settings
from backend.contracts.backtesting import CanonicalCandle, HistoricalDecisionContext
from backend.contracts.market_behaviour import MarketBehaviourDecision
from backend.contracts.market_data import (
    CanonicalInstrument,
    CanonicalTick,
    FreshnessStatus,
    MarketDataSourceMode,
)
from backend.contracts.trade_strategy import TradeMode, TradeStrategyContext
from backend.core.enums import AppMode, TradePermission, TradeSide
from backend.modules.connection.service import ConnectionService
from backend.modules.market_behaviour.service import MarketBehaviourService
from backend.modules.market_data.service import MarketDataService


class TradeStrategyContextBuilder:
    def __init__(
        self,
        settings: Settings,
        market_behaviour: MarketBehaviourService,
        market_data: MarketDataService,
        connection: ConnectionService,
    ) -> None:
        self.settings = settings
        self.market_behaviour = market_behaviour
        self.market_data = market_data
        self.connection = connection

    def from_current(self) -> TradeStrategyContext:
        decision = self.market_behaviour.get_current_decision()
        market = self.market_behaviour.get_latest_context()
        side = self._side(decision)
        selected = market.selected_ce_latest if side is TradeSide.CE else market.selected_pe_latest
        opposite = market.selected_pe_latest if side is TradeSide.CE else market.selected_ce_latest
        selected_candles = (
            market.selected_ce_1m_candles if side is TradeSide.CE else market.selected_pe_1m_candles
        )
        opposite_candles = (
            market.selected_pe_1m_candles if side is TradeSide.CE else market.selected_ce_1m_candles
        )
        instrument = self._instrument(selected)
        source_mode = market.source_mode
        app_mode = AppMode.DRY_RUN
        if source_mode == "BACKTEST":
            app_mode = AppMode.BACKTEST
        elif source_mode == "FAKE_REPLAY":
            app_mode = AppMode.PAPER
        return TradeStrategyContext(
            source_mode=source_mode,
            app_mode=app_mode,
            selected_mode=TradeMode(self.settings.selected_trade_mode),
            selected_side=side,
            selected_lots=self.settings.selected_lots,
            market_decision=decision,
            selected_contract=instrument,
            selected_tick=selected,
            opposite_tick=opposite,
            futures_tick=market.nifty_futures_latest,
            selected_candles=selected_candles,
            opposite_candles=opposite_candles,
            futures_candles=market.futures_1m_candles,
            evaluation_time=market.generated_at,
        )

    def from_historical(
        self,
        historical: HistoricalDecisionContext,
        market_decision: MarketBehaviourDecision,
    ) -> TradeStrategyContext:
        side = self._side(market_decision)
        selected_history = (
            historical.visible_selected_ce_history
            if side is TradeSide.CE
            else historical.visible_selected_pe_history
        )
        opposite_history = (
            historical.visible_selected_pe_history
            if side is TradeSide.CE
            else historical.visible_selected_ce_history
        )
        selected_latest = selected_history[-1] if selected_history else None
        opposite_latest = opposite_history[-1] if opposite_history else None
        selected_tick = self._tick_from_candle(selected_latest)
        opposite_tick = self._tick_from_candle(opposite_latest)
        futures_latest = (
            historical.visible_futures_history[-1] if historical.visible_futures_history else None
        )
        return TradeStrategyContext(
            source_mode="BACKTEST",
            app_mode=AppMode.BACKTEST,
            selected_mode=TradeMode(self.settings.selected_trade_mode),
            selected_side=side,
            selected_lots=self.settings.selected_lots,
            market_decision=market_decision,
            selected_contract=self._instrument_from_candle(selected_latest),
            selected_tick=selected_tick,
            opposite_tick=opposite_tick,
            futures_tick=self._tick_from_candle(futures_latest),
            selected_candles=tuple(
                candle
                for candle in selected_history
                if candle.timestamp <= historical.decision_time
            ),
            opposite_candles=tuple(
                candle
                for candle in opposite_history
                if candle.timestamp <= historical.decision_time
            ),
            futures_candles=tuple(
                candle
                for candle in historical.visible_futures_history
                if candle.timestamp <= historical.decision_time
            ),
            evaluation_time=historical.decision_time,
        )

    def _instrument(self, tick: CanonicalTick | None) -> CanonicalInstrument | None:
        if tick is None:
            return None
        if tick.instrument_token is not None:
            found = self.connection.manager.lookup_instrument_by_token(tick.instrument_token)
            if found is not None:
                return found
        return self.connection.manager.lookup_instrument_by_symbol(tick.tradingsymbol)

    @staticmethod
    def _side(decision: MarketBehaviourDecision) -> TradeSide:
        if decision.trade_permission in {
            TradePermission.READY_CE,
            TradePermission.WATCH_CE,
        }:
            return TradeSide.CE
        if decision.trade_permission in {
            TradePermission.READY_PE,
            TradePermission.WATCH_PE,
        }:
            return TradeSide.PE
        return decision.preferred_side

    @staticmethod
    def _tick_from_candle(candle: CanonicalCandle | None) -> CanonicalTick | None:
        if candle is None:
            return None
        return CanonicalTick(
            instrument_token=candle.instrument_token,
            tradingsymbol=candle.tradingsymbol,
            exchange=candle.exchange,
            segment=candle.segment,
            instrument_type=candle.instrument_type,
            last_price=candle.close,
            day_open=candle.open,
            day_high=candle.high,
            day_low=candle.low,
            best_bid=candle.best_bid or candle.bid,
            best_ask=candle.best_ask or candle.ask,
            spread=candle.spread,
            spread_percent=candle.spread_percent,
            last_trade_time=candle.last_trade_time,
            exchange_timestamp=candle.exchange_timestamp or candle.timestamp,
            local_received_timestamp=candle.local_received_timestamp,
            source="BACKTEST_CANONICAL_CANDLE",
            source_mode=MarketDataSourceMode.MANUAL_TEST,
            freshness_status=FreshnessStatus.LIVE_FRESH,
            quality_score=100,
        )

    def _instrument_from_candle(self, candle: CanonicalCandle | None) -> CanonicalInstrument | None:
        if candle is None:
            return None
        found = None
        if candle.instrument_token is not None:
            found = self.connection.manager.lookup_instrument_by_token(candle.instrument_token)
        if found is not None:
            return found
        instrument_type = candle.instrument_type
        return CanonicalInstrument(
            instrument_token=candle.instrument_token,
            tradingsymbol=candle.tradingsymbol,
            exchange=candle.exchange,
            segment=candle.segment,
            instrument_type=instrument_type,
            tick_size=self.settings.default_backtest_tick_size,
            lot_size=self.settings.default_backtest_lot_size,
            is_active=True,
            source="BACKTEST_CONTEXT_ASSUMPTION",
        )
