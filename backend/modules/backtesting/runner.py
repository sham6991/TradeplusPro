"""Synchronous deterministic historical runner with explicit assumptions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from time import perf_counter
from uuid import uuid4

from app.settings import Settings
from backend.contracts.backtest_metrics import BacktestMetrics
from backend.contracts.backtest_orders import (
    BacktestAccount,
    BacktestFillSource,
    BacktestOrder,
    BacktestOrderRole,
    BacktestOrderStatus,
    BacktestSampleQuality,
    BacktestTrade,
    InvalidSample,
    MissedTrade,
    SkippedSetup,
)
from backend.contracts.backtest_reports import (
    BacktestAssumption,
    BacktestReliabilityReport,
    EquityCurvePoint,
    NoLookaheadViolation,
)
from backend.contracts.backtesting import (
    AlignmentReport,
    BacktestDataset,
    BacktestFillModel,
    BacktestInstrumentRole,
    BacktestRunRequest,
    BacktestSession,
    BacktestStatus,
    CanonicalCandle,
    FixtureSignal,
    SameCandleRule,
)
from backend.contracts.trade_strategy import (
    EntryReadiness,
    InitialSLPlan,
    TargetPlan,
    TradeThesis,
)
from backend.core.enums import TradeSide
from backend.core.time_utils import utc_now
from backend.modules.backtesting.alignment import BacktestAlignmentEngine
from backend.modules.backtesting.dataset import BacktestDatasetManager
from backend.modules.backtesting.fill_engine import BacktestFillEngine, HistoricalFill
from backend.modules.backtesting.fixture_strategy import FixtureStrategyAdapter
from backend.modules.backtesting.historical_clock import BacktestHistoricalClock
from backend.modules.backtesting.metrics import (
    BacktestMetricsEngine,
    BacktestReliabilityEngine,
)
from backend.modules.backtesting.no_lookahead import NoLookaheadGuard
from backend.modules.backtesting.sl_limit import BacktestSlLimitSimulator
from backend.modules.backtesting.strategy_adapter import BacktestStrategyAdapter
from backend.modules.paper_broker.charges import PaperChargesEngine


@dataclass
class BacktestRunRecord:
    session: BacktestSession
    alignment: AlignmentReport
    metrics: BacktestMetrics
    reliability: BacktestReliabilityReport
    account: BacktestAccount
    trades: list[BacktestTrade]
    orders: list[BacktestOrder]
    equity_curve: list[EquityCurvePoint]
    skipped_setups: list[SkippedSetup]
    missed_trades: list[MissedTrade]
    invalid_samples: list[InvalidSample]
    assumptions: list[BacktestAssumption]
    violations: list[NoLookaheadViolation]

    def payload(self) -> dict[str, object]:
        return {
            "session": self.session.model_dump(mode="json"),
            "alignment": self.alignment.model_dump(mode="json"),
            "metrics": self.metrics.model_dump(mode="json"),
            "reliability": self.reliability.model_dump(mode="json"),
            "account": self.account.model_dump(mode="json"),
            "trades": [item.model_dump(mode="json") for item in self.trades],
            "orders": [item.model_dump(mode="json") for item in self.orders],
            "equity_curve": [item.model_dump(mode="json") for item in self.equity_curve],
            "skipped_setups": [item.model_dump(mode="json") for item in self.skipped_setups],
            "missed_trades": [item.model_dump(mode="json") for item in self.missed_trades],
            "invalid_samples": [item.model_dump(mode="json") for item in self.invalid_samples],
            "assumptions": [item.model_dump(mode="json") for item in self.assumptions],
            "violations": [item.model_dump(mode="json") for item in self.violations],
        }


class BacktestRunner:
    def __init__(
        self,
        settings: Settings,
        datasets: BacktestDatasetManager,
        alignment: BacktestAlignmentEngine,
    ) -> None:
        self.settings = settings
        self.datasets = datasets
        self.alignment = alignment
        self.fill_engine = BacktestFillEngine(settings)
        self.sl_simulator = BacktestSlLimitSimulator(self.fill_engine)
        self.charges = PaperChargesEngine()
        self.metrics_engine = BacktestMetricsEngine()
        self.reliability_engine = BacktestReliabilityEngine()

    def run(
        self,
        request: BacktestRunRequest,
        adapter: BacktestStrategyAdapter,
    ) -> BacktestRunRecord:
        started = perf_counter()
        if (
            request.fill_model is BacktestFillModel.OPTIMISTIC
            and not self.settings.backtest_optimistic_fills_allowed
        ):
            raise ValueError("Optimistic backtest fills are locked off.")
        if (
            request.same_candle_rule is SameCandleRule.OPTIMISTIC_FAVORABLE_FIRST
            and not self.settings.allow_optimistic_same_candle_resolution
        ):
            raise ValueError("Optimistic same-candle resolution is locked off.")
        if request.use_uploaded_indicators:
            raise ValueError("Uploaded indicator values are not trusted in Phase 6.")
        selected = [self.datasets.get(dataset_id) for dataset_id in request.dataset_ids]
        alignment = self.alignment.preview(request.dataset_ids)
        backtest_id = f"BACKTEST_{uuid4().hex[:12]}"
        session = BacktestSession(
            backtest_id=backtest_id,
            status=BacktestStatus.RUNNING,
            started_at=utc_now(),
            strategy_adapter_name=adapter.get_adapter_name(),
            strategy_adapter_type=adapter.get_adapter_type(),
            data_source_type="UPLOADED_CANONICAL_CSV",
            dataset_ids=request.dataset_ids,
            config_snapshot=request.model_dump(mode="json"),
            initial_balance=request.initial_balance,
            selected_lots=request.selected_lots,
            selected_ce_contract=request.selected_ce_contract,
            selected_pe_contract=request.selected_pe_contract,
            fill_model=request.fill_model,
            intrabar_assumption=request.intrabar_assumption,
            same_candle_rule=request.same_candle_rule,
        )
        account = BacktestAccount(
            backtest_id=backtest_id,
            initial_balance=request.initial_balance,
            current_balance=request.initial_balance,
            available_balance=request.initial_balance,
        )
        guard = NoLookaheadGuard()
        trades: list[BacktestTrade] = []
        orders: list[BacktestOrder] = []
        equity: list[EquityCurvePoint] = []
        skipped: list[SkippedSetup] = []
        missed: list[MissedTrade] = []
        invalid: list[InvalidSample] = []
        assumptions: list[BacktestAssumption] = []
        adapter.on_backtest_start(request, selected)
        fixture = adapter if isinstance(adapter, FixtureStrategyAdapter) else None
        signals = request.fixture_signals if fixture else []
        clock = BacktestHistoricalClock(self.datasets, request.dataset_ids)
        if fixture:
            assumptions.append(
                self._assumption(
                    "STRATEGY",
                    "Fixture strategy is TEST_ONLY and does not represent Module 1/2.",
                )
            )
        else:
            generated_signals: list[FixtureSignal] = []
            for decision_time in clock.timeline:
                historical = clock.context_at(decision_time)
                market_decision = adapter.evaluate_market_behaviour(historical)
                strategy_decision = adapter.evaluate_trade_strategy(historical, market_decision)
                sl_plan = strategy_decision.initial_sl_plan
                target_plan = strategy_decision.target_plan
                if (
                    strategy_decision.entry_readiness is EntryReadiness.READY
                    and strategy_decision.trade_allowed
                    and strategy_decision.entry_price_plan is not None
                    and isinstance(sl_plan, InitialSLPlan)
                    and sl_plan.initial_sl_trigger is not None
                    and sl_plan.initial_sl_limit is not None
                    and isinstance(target_plan, TargetPlan)
                    and target_plan.primary_target is not None
                ):
                    thesis = strategy_decision.trade_thesis
                    reason = (
                        thesis.thesis_name
                        if isinstance(thesis, TradeThesis)
                        else "Phase 8 Module 2 READY decision"
                    )
                    generated_signals.append(
                        FixtureSignal(
                            timestamp=decision_time,
                            side=strategy_decision.selected_side,
                            entry_limit_price=strategy_decision.entry_price_plan,
                            sl_trigger_price=sl_plan.initial_sl_trigger,
                            sl_limit_price=sl_plan.initial_sl_limit,
                            target_limit_price=target_plan.primary_target,
                            lots=request.selected_lots,
                            reason=reason,
                        )
                    )
                else:
                    skipped.append(
                        SkippedSetup(
                            skipped_setup_id=f"SKIP_{uuid4().hex[:12]}",
                            timestamp=decision_time,
                            reason_category="MODULE_2_BLOCK",
                            reason="; ".join(
                                strategy_decision.block_reasons
                                or strategy_decision.missing_confirmations
                                or [f"Entry state is {strategy_decision.entry_readiness.value}."]
                            ),
                            side=strategy_decision.selected_side,
                            tradingsymbol=(
                                strategy_decision.selected_contract.tradingsymbol
                                if strategy_decision.selected_contract
                                else None
                            ),
                            sample_quality=BacktestSampleQuality.VALID_SAMPLE,
                            snapshots={
                                "market_behaviour": market_decision.model_dump(mode="json"),
                                "trade_strategy": strategy_decision.model_dump(mode="json"),
                            },
                        )
                    )
            signals = generated_signals
        last_exit_time: datetime | None = None
        for signal in sorted(signals, key=lambda item: item.timestamp):
            if last_exit_time is not None and signal.timestamp <= last_exit_time:
                continue
            context = clock.context_at(signal.timestamp)
            for visible_history in (
                context.visible_futures_history,
                context.visible_spot_history,
                context.visible_banknifty_history,
                context.visible_selected_ce_history,
                context.visible_selected_pe_history,
            ):
                for historical_candle in visible_history:
                    guard.assert_visible(
                        data_timestamp=historical_candle.timestamp,
                        decision_time=signal.timestamp,
                        module=adapter.get_adapter_name(),
                    )
            market_decision = adapter.evaluate_market_behaviour(context)
            adapter.evaluate_trade_strategy(context, market_decision)
            result = self._run_signal(
                backtest_id=backtest_id,
                request=request,
                signal=signal,
                account=account,
                selected=selected,
                orders=orders,
                skipped=skipped,
                missed=missed,
                invalid=invalid,
                assumptions=assumptions,
                alignment=alignment,
            )
            if result is None:
                continue
            trade, account = result
            trades.append(trade)
            equity.append(self._equity_point(account, trade))
            last_exit_time = trade.exit_time
        adapter.on_backtest_end(trades)
        data_quality = (
            sum(item.data_quality_score for item in selected) / len(selected) if selected else 0
        )
        ambiguous_count = sum(item.same_candle_ambiguous for item in trades)
        reliability = self.reliability_engine.calculate(
            alignment=alignment,
            data_quality=data_quality,
            assumptions_count=len(assumptions),
            invalid_count=len(invalid),
            trade_count=len(trades),
            violation_count=len(guard.violations),
            fill_model=request.fill_model,
            ambiguous_count=ambiguous_count,
        )
        metrics = self.metrics_engine.calculate(
            initial_balance=request.initial_balance,
            trades=trades,
            orders=orders,
            equity_curve=equity,
            skipped=skipped,
            missed=missed,
            invalid=invalid,
            violations=guard.violations,
            alignment=alignment,
            reliability_score=reliability.reliability_score,
        )
        elapsed = (perf_counter() - started) * 1000
        session = session.model_copy(
            update={
                "status": (
                    BacktestStatus.COMPLETED_WITH_WARNINGS
                    if assumptions or invalid
                    else BacktestStatus.COMPLETED
                ),
                "completed_at": utc_now(),
                "final_balance": account.current_balance,
                "execution_time_ms": round(elapsed, 3),
                "total_rows_processed": sum(item.row_count for item in selected),
                "total_decision_points": len(signals),
                "total_trades": len(trades),
                "total_skipped_setups": len(skipped),
                "total_missed_trades": len(missed),
                "total_invalid_samples": len(invalid),
                "total_no_lookahead_violations": len(guard.violations),
                "warnings": [item.message for item in assumptions],
            }
        )
        return BacktestRunRecord(
            session=session,
            alignment=alignment,
            metrics=metrics,
            reliability=reliability,
            account=account,
            trades=trades,
            orders=orders,
            equity_curve=equity,
            skipped_setups=skipped,
            missed_trades=missed,
            invalid_samples=invalid,
            assumptions=assumptions,
            violations=list(guard.violations),
        )

    def _run_signal(
        self,
        *,
        backtest_id: str,
        request: BacktestRunRequest,
        signal: FixtureSignal,
        account: BacktestAccount,
        selected: list[BacktestDataset],
        orders: list[BacktestOrder],
        skipped: list[SkippedSetup],
        missed: list[MissedTrade],
        invalid: list[InvalidSample],
        assumptions: list[BacktestAssumption],
        alignment: AlignmentReport,
    ) -> tuple[BacktestTrade, BacktestAccount] | None:
        metadata = self._execution_dataset(selected, signal.side, request)
        records = self.datasets.records(metadata.dataset_id)
        exact_index = next(
            (index for index, candle in enumerate(records) if candle.timestamp == signal.timestamp),
            None,
        )
        if exact_index is None:
            skipped.append(
                SkippedSetup(
                    skipped_setup_id=f"SKIP_{uuid4().hex[:12]}",
                    timestamp=signal.timestamp,
                    reason_category="EXECUTION_CANDLE_MISSING",
                    reason="No exact execution candle exists at decision time.",
                    side=signal.side,
                    tradingsymbol=metadata.tradingsymbol,
                    sample_quality=(BacktestSampleQuality.INVALID_SAMPLE_MISSING_EXECUTION_CANDLE),
                )
            )
            invalid.append(
                InvalidSample(
                    invalid_sample_id=f"INVALID_{uuid4().hex[:12]}",
                    timestamp=signal.timestamp,
                    sample_quality=(BacktestSampleQuality.INVALID_SAMPLE_MISSING_EXECUTION_CANDLE),
                    reason="Exact execution timestamp missing.",
                )
            )
            return None
        entry_index = exact_index if self.settings.allow_same_candle_entry_exit else exact_index + 1
        if entry_index >= len(records):
            return self._miss_entry(signal, metadata, records[exact_index], request, missed)
        lot_size, tick_size = self._contract_values(metadata, assumptions)
        quantity = signal.lots * lot_size
        required = signal.entry_limit_price * quantity
        if required > account.available_balance:
            skipped.append(
                SkippedSetup(
                    skipped_setup_id=f"SKIP_{uuid4().hex[:12]}",
                    timestamp=signal.timestamp,
                    reason_category="INSUFFICIENT_BALANCE",
                    reason="Historical premium cost exceeds backtest balance.",
                    side=signal.side,
                    tradingsymbol=metadata.tradingsymbol,
                    sample_quality=BacktestSampleQuality.VALID_SAMPLE,
                )
            )
            return None
        entry_candle = records[entry_index]
        fill = self.fill_engine.buy_limit(
            entry_candle,
            limit_price=self._round_tick(signal.entry_limit_price, tick_size),
            quantity=quantity,
            tick_size=tick_size,
            fill_model=request.fill_model,
        )
        entry_order = self._entry_order(
            backtest_id, signal, metadata, quantity, entry_candle, request, fill
        )
        orders.append(entry_order)
        if not fill.filled:
            self._miss_entry(signal, metadata, entry_candle, request, missed)
            return None
        if fill.pending_quantity:
            assumptions.append(
                self._assumption(
                    "PARTIAL_FILL",
                    "Entry quantity was capped by historical depth replay.",
                    entry_candle.timestamp,
                )
            )
        trade_id = f"BT_TRD_{uuid4().hex[:12]}"
        entry_order = entry_order.model_copy(update={"trade_id": trade_id})
        orders[-1] = entry_order
        orders.append(
            self._protective_order(
                backtest_id,
                trade_id,
                signal,
                metadata,
                fill.quantity,
                entry_candle,
                request,
            )
        )
        exit_result = self._find_exit(
            records=records,
            start_index=entry_index,
            signal=signal,
            quantity=fill.quantity,
            tick_size=tick_size,
            request=request,
        )
        exit_candle, exit_fill, exit_reason, ambiguous, resolution, sl_missed = exit_result
        exit_order = self._exit_order(
            backtest_id,
            trade_id,
            signal,
            metadata,
            fill.quantity,
            exit_candle,
            request,
            exit_fill,
            exit_reason,
            sl_missed,
        )
        orders.append(exit_order)
        charges = (
            self.charges.calculate(
                buy_price=fill.price,
                sell_price=exit_fill.price,
                quantity=fill.quantity,
            ).total_charges
            if request.charges_enabled
            else 0
        )
        gross = (exit_fill.price - fill.price) * fill.quantity
        net = gross - charges
        balance_after = account.current_balance + net
        sample_quality = (
            BacktestSampleQuality.INVALID_SAMPLE_AMBIGUOUS_SAME_CANDLE
            if ambiguous and request.same_candle_rule is SameCandleRule.BLOCK_SAME_CANDLE_EXIT
            else BacktestSampleQuality.VALID_SAMPLE
        )
        if sample_quality is not BacktestSampleQuality.VALID_SAMPLE:
            invalid.append(
                InvalidSample(
                    invalid_sample_id=f"INVALID_{uuid4().hex[:12]}",
                    timestamp=exit_candle.timestamp,
                    sample_quality=sample_quality,
                    reason="Same-candle path was unresolved.",
                    trade_id=trade_id,
                )
            )
        trade = BacktestTrade(
            backtest_id=backtest_id,
            trade_id=trade_id,
            strategy_adapter_name="Fixture Strategy Adapter [TEST_ONLY]",
            strategy_adapter_type=request.strategy_adapter,
            side=signal.side,
            tradingsymbol=metadata.tradingsymbol,
            lots=signal.lots,
            lot_size=lot_size,
            quantity=fill.quantity,
            entry_time=entry_candle.timestamp,
            entry_limit_price=signal.entry_limit_price,
            entry_average_price=fill.price,
            entry_filled_quantity=fill.quantity,
            entry_fill_source=fill.source,
            initial_sl_trigger=signal.sl_trigger_price,
            initial_sl_limit=signal.sl_limit_price,
            target_limit_price=signal.target_limit_price,
            exit_time=exit_candle.timestamp,
            exit_average_price=exit_fill.price,
            exit_reason=exit_reason,
            exit_source=exit_fill.source,
            gross_pnl=round(gross, 2),
            charges=charges,
            net_pnl=round(net, 2),
            balance_before=account.current_balance,
            balance_after=round(balance_after, 2),
            mfe=round(max(candle.high for candle in records[entry_index:]) - fill.price, 2),
            mae=round(min(candle.low for candle in records[entry_index:]) - fill.price, 2),
            time_in_trade_seconds=(exit_candle.timestamp - entry_candle.timestamp).total_seconds(),
            intrabar_assumption=request.intrabar_assumption,
            same_candle_rule=request.same_candle_rule,
            same_candle_ambiguous=ambiguous,
            same_candle_resolution=resolution,
            data_quality_at_entry=metadata.data_quality_score,
            data_quality_at_exit=metadata.data_quality_score,
            alignment_quality=alignment.timestamp_alignment_score,
            sample_quality=sample_quality,
            sl_limit_missed=sl_missed,
            remarks=["TEST_ONLY fixture-driven trade."],
        )
        updated_account = account.model_copy(
            update={
                "current_balance": round(balance_after, 2),
                "available_balance": round(balance_after, 2),
                "realized_pnl": round(account.realized_pnl + net, 2),
                "gross_pnl": round(account.gross_pnl + gross, 2),
                "charges": round(account.charges + charges, 2),
                "net_pnl": round(account.net_pnl + net, 2),
                "max_profit_seen": max(account.max_profit_seen, net),
                "max_loss_seen": min(account.max_loss_seen, net),
                "trades_taken": account.trades_taken + 1,
                "last_updated_at": utc_now(),
            }
        )
        return trade, updated_account

    def _find_exit(
        self,
        *,
        records: tuple[CanonicalCandle, ...],
        start_index: int,
        signal: FixtureSignal,
        quantity: int,
        tick_size: float,
        request: BacktestRunRequest,
    ) -> tuple[CanonicalCandle, HistoricalFill, str, bool, str, bool]:
        candles = records  # kept local to make the forward-only slice obvious
        for candle in candles[start_index + 1 :]:
            target_hit = candle.high >= signal.target_limit_price
            sl_hit = candle.low <= signal.sl_trigger_price
            if sl_hit:
                outcome = self.sl_simulator.evaluate(
                    candle,
                    trigger_price=signal.sl_trigger_price,
                    limit_price=signal.sl_limit_price,
                    quantity=quantity,
                    tick_size=tick_size,
                    fill_model=request.fill_model,
                    intrabar=request.intrabar_assumption,
                    same_candle_rule=request.same_candle_rule,
                )
                if target_hit and (
                    request.same_candle_rule is SameCandleRule.OPTIMISTIC_FAVORABLE_FIRST
                ):
                    target = self.fill_engine.sell_limit(
                        candle,
                        limit_price=signal.target_limit_price,
                        quantity=quantity,
                        tick_size=tick_size,
                        fill_model=request.fill_model,
                    )
                    return candle, target, "TARGET", True, "FAVORABLE_FIRST", False
                if outcome.missed:
                    emergency = HistoricalFill(
                        True,
                        quantity,
                        0,
                        candle.close,
                        BacktestFillSource.OHLC_TOUCH,
                        self.settings.emergency_exit_slippage_ticks,
                        "SL limit missed; historical emergency close used.",
                    )
                    return (
                        candle,
                        emergency,
                        "SL_LIMIT_MISSED_RECOVERY",
                        target_hit or outcome.ambiguous,
                        outcome.resolution,
                        True,
                    )
                if outcome.filled:
                    sl_fill = HistoricalFill(
                        True,
                        quantity,
                        0,
                        outcome.price,
                        outcome.source,
                        0,
                        "Protective SELL SL limit filled.",
                    )
                    return (
                        candle,
                        sl_fill,
                        "PROTECTIVE_SL",
                        target_hit or outcome.ambiguous,
                        outcome.resolution,
                        False,
                    )
            if target_hit:
                target = self.fill_engine.sell_limit(
                    candle,
                    limit_price=signal.target_limit_price,
                    quantity=quantity,
                    tick_size=tick_size,
                    fill_model=request.fill_model,
                )
                if target.filled:
                    return candle, target, "TARGET", False, "TARGET_ONLY", False
        final = candles[-1]
        square_off = HistoricalFill(
            True,
            quantity,
            0,
            final.close,
            BacktestFillSource.OHLC_TOUCH,
            0,
            "End-of-data historical square-off.",
        )
        return final, square_off, "END_OF_DATA", False, "SQUARE_OFF", False

    def _execution_dataset(
        self,
        selected: list[BacktestDataset],
        side: TradeSide,
        request: BacktestRunRequest,
    ) -> BacktestDataset:
        role = (
            BacktestInstrumentRole.SELECTED_CE_EXECUTION
            if side is TradeSide.CE
            else BacktestInstrumentRole.SELECTED_PE_EXECUTION
        )
        contract = (
            request.selected_ce_contract if side is TradeSide.CE else request.selected_pe_contract
        )
        matches = [
            item
            for item in selected
            if item.instrument_role is role and (contract is None or item.tradingsymbol == contract)
        ]
        if len(matches) != 1:
            raise ValueError("Fixture signal requires one explicit selected CE/PE dataset.")
        return matches[0]

    def _contract_values(
        self,
        metadata: BacktestDataset,
        assumptions: list[BacktestAssumption],
    ) -> tuple[int, float]:
        lot_size = metadata.lot_size
        tick_size = metadata.tick_size
        if lot_size is None:
            if not self.settings.allow_backtest_lot_size_assumption:
                raise ValueError("Historical lot size is missing.")
            lot_size = self.settings.default_backtest_lot_size
            assumptions.append(
                self._assumption(
                    "CONTRACT_METADATA",
                    f"Assumed historical lot size {lot_size}.",
                )
            )
        if tick_size is None:
            if not self.settings.allow_backtest_tick_size_assumption:
                raise ValueError("Historical tick size is missing.")
            tick_size = self.settings.default_backtest_tick_size
            assumptions.append(
                self._assumption(
                    "CONTRACT_METADATA",
                    f"Assumed historical tick size {tick_size}.",
                )
            )
        return lot_size, tick_size

    @staticmethod
    def _round_tick(price: float, tick_size: float) -> float:
        return round(round(price / tick_size) * tick_size, 4)

    def _entry_order(
        self,
        backtest_id: str,
        signal: FixtureSignal,
        metadata: BacktestDataset,
        quantity: int,
        candle: CanonicalCandle,
        request: BacktestRunRequest,
        fill: HistoricalFill,
    ) -> BacktestOrder:
        status = (
            BacktestOrderStatus.BACKTEST_ORDER_PARTIALLY_FILLED
            if fill.filled and fill.pending_quantity
            else BacktestOrderStatus.BACKTEST_ORDER_FILLED
            if fill.filled
            else BacktestOrderStatus.BACKTEST_ORDER_OPEN
        )
        return BacktestOrder(
            backtest_order_id=f"BT_ORD_{uuid4().hex[:12]}",
            backtest_id=backtest_id,
            order_role=BacktestOrderRole.ENTRY,
            tradingsymbol=metadata.tradingsymbol,
            instrument_token=metadata.instrument_token,
            instrument_type=metadata.instrument_type or signal.side.value,
            side=signal.side,
            transaction_type="BUY",
            order_type="LIMIT",
            quantity=quantity,
            price=signal.entry_limit_price,
            status=status,
            filled_quantity=fill.quantity,
            pending_quantity=fill.pending_quantity,
            average_price=fill.price,
            created_time=signal.timestamp,
            updated_time=candle.timestamp,
            filled_time=candle.timestamp if fill.filled else None,
            fill_model=request.fill_model,
            fill_source=fill.source,
            slippage_ticks=fill.slippage_ticks,
            slippage_reason=fill.reason,
            intrabar_assumption=request.intrabar_assumption,
            same_candle_rule_used=request.same_candle_rule,
            data_quality_at_order=metadata.data_quality_score,
        )

    @staticmethod
    def _protective_order(
        backtest_id: str,
        trade_id: str,
        signal: FixtureSignal,
        metadata: BacktestDataset,
        quantity: int,
        candle: CanonicalCandle,
        request: BacktestRunRequest,
    ) -> BacktestOrder:
        return BacktestOrder(
            backtest_order_id=f"BT_ORD_{uuid4().hex[:12]}",
            backtest_id=backtest_id,
            trade_id=trade_id,
            order_role=BacktestOrderRole.PROTECTIVE_SL,
            tradingsymbol=metadata.tradingsymbol,
            instrument_token=metadata.instrument_token,
            instrument_type=metadata.instrument_type or signal.side.value,
            side=signal.side,
            transaction_type="SELL",
            order_type="SL",
            quantity=quantity,
            price=signal.sl_limit_price,
            trigger_price=signal.sl_trigger_price,
            status=BacktestOrderStatus.BACKTEST_SL_TRIGGER_PENDING,
            pending_quantity=quantity,
            created_time=candle.timestamp,
            updated_time=candle.timestamp,
            fill_model=request.fill_model,
            intrabar_assumption=request.intrabar_assumption,
            same_candle_rule_used=request.same_candle_rule,
            data_quality_at_order=metadata.data_quality_score,
        )

    @staticmethod
    def _exit_order(
        backtest_id: str,
        trade_id: str,
        signal: FixtureSignal,
        metadata: BacktestDataset,
        quantity: int,
        candle: CanonicalCandle,
        request: BacktestRunRequest,
        fill: HistoricalFill,
        reason: str,
        sl_missed: bool,
    ) -> BacktestOrder:
        is_sl = reason in {"PROTECTIVE_SL", "SL_LIMIT_MISSED_RECOVERY"}
        return BacktestOrder(
            backtest_order_id=f"BT_ORD_{uuid4().hex[:12]}",
            backtest_id=backtest_id,
            trade_id=trade_id,
            order_role=(
                BacktestOrderRole.PROTECTIVE_SL
                if is_sl
                else BacktestOrderRole.TARGET_EXIT
                if reason == "TARGET"
                else BacktestOrderRole.SQUARE_OFF_EXIT
            ),
            tradingsymbol=metadata.tradingsymbol,
            instrument_token=metadata.instrument_token,
            instrument_type=metadata.instrument_type or signal.side.value,
            side=signal.side,
            transaction_type="SELL",
            order_type="SL" if is_sl else "LIMIT",
            quantity=quantity,
            price=fill.price,
            trigger_price=signal.sl_trigger_price if is_sl else None,
            status=(
                BacktestOrderStatus.BACKTEST_SL_LIMIT_MISSED
                if sl_missed
                else BacktestOrderStatus.BACKTEST_SL_LIMIT_FILLED
                if reason == "PROTECTIVE_SL"
                else BacktestOrderStatus.BACKTEST_EXIT_FILLED
            ),
            filled_quantity=quantity,
            average_price=fill.price,
            created_time=candle.timestamp,
            updated_time=candle.timestamp,
            filled_time=candle.timestamp,
            fill_model=request.fill_model,
            fill_source=fill.source,
            slippage_ticks=fill.slippage_ticks,
            slippage_reason=fill.reason,
            intrabar_assumption=request.intrabar_assumption,
            same_candle_rule_used=request.same_candle_rule,
            data_quality_at_order=metadata.data_quality_score,
            notes=reason,
        )

    @staticmethod
    def _miss_entry(
        signal: FixtureSignal,
        metadata: BacktestDataset,
        candle: CanonicalCandle,
        request: BacktestRunRequest,
        missed: list[MissedTrade],
    ) -> None:
        missed.append(
            MissedTrade(
                missed_trade_id=f"MISS_{uuid4().hex[:12]}",
                timestamp=signal.timestamp,
                side=signal.side,
                tradingsymbol=metadata.tradingsymbol,
                intended_entry_price=signal.entry_limit_price,
                available_ohlc={
                    "open": candle.open,
                    "high": candle.high,
                    "low": candle.low,
                    "close": candle.close,
                },
                fill_model=request.fill_model,
                miss_reason="BUY LIMIT was not reached before the fixture setup expired.",
            )
        )
        return None

    @staticmethod
    def _assumption(
        category: str, message: str, timestamp: datetime | None = None
    ) -> BacktestAssumption:
        return BacktestAssumption(
            assumption_id=f"ASSUME_{uuid4().hex[:12]}",
            category=category,
            message=message,
            timestamp=timestamp,
        )

    @staticmethod
    def _equity_point(account: BacktestAccount, trade: BacktestTrade) -> EquityCurvePoint:
        peak = max(account.initial_balance, account.current_balance - trade.net_pnl)
        drawdown = max(0, peak - account.current_balance)
        return EquityCurvePoint(
            timestamp=trade.exit_time,
            balance=account.current_balance,
            equity=account.current_balance,
            realized_pnl=account.realized_pnl,
            unrealized_pnl=0,
            drawdown=round(drawdown, 2),
            drawdown_percent=round(drawdown / peak * 100, 4) if peak else 0,
            trade_id=trade.trade_id,
            event_type="TRADE_CLOSED",
        )
