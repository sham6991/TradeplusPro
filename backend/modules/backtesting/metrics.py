"""Net-P&L equity, drawdown, metrics, and reliability calculations."""

from backend.contracts.backtest_metrics import BacktestMetrics
from backend.contracts.backtest_orders import (
    BacktestOrder,
    BacktestOrderStatus,
    BacktestSampleQuality,
    BacktestTrade,
    InvalidSample,
    MissedTrade,
    SkippedSetup,
)
from backend.contracts.backtest_reports import (
    BacktestReliabilityReport,
    BacktestReliabilityStatus,
    EquityCurvePoint,
    NoLookaheadViolation,
)
from backend.contracts.backtesting import AlignmentReport, BacktestFillModel


class BacktestMetricsEngine:
    def calculate(
        self,
        *,
        initial_balance: float,
        trades: list[BacktestTrade],
        orders: list[BacktestOrder],
        equity_curve: list[EquityCurvePoint],
        skipped: list[SkippedSetup],
        missed: list[MissedTrade],
        invalid: list[InvalidSample],
        violations: list[NoLookaheadViolation],
        alignment: AlignmentReport,
        reliability_score: float,
    ) -> BacktestMetrics:
        gross = sum(trade.gross_pnl for trade in trades)
        charges = sum(trade.charges for trade in trades)
        net = sum(trade.net_pnl for trade in trades)
        wins = [trade.net_pnl for trade in trades if trade.net_pnl > 0]
        losses = [trade.net_pnl for trade in trades if trade.net_pnl < 0]
        breakeven = len(trades) - len(wins) - len(losses)
        valid = [
            trade for trade in trades if trade.sample_quality is BacktestSampleQuality.VALID_SAMPLE
        ]
        max_drawdown = max((point.drawdown for point in equity_curve), default=0)
        max_drawdown_percent = max((point.drawdown_percent for point in equity_curve), default=0)
        return BacktestMetrics(
            initial_balance=initial_balance,
            final_balance=round(initial_balance + net, 2),
            gross_pnl=round(gross, 2),
            total_charges=round(charges, 2),
            net_pnl=round(net, 2),
            return_percent=round(net / initial_balance * 100, 4),
            total_trades=len(trades),
            valid_trades=len(valid),
            invalid_samples=len(invalid),
            winning_trades=len(wins),
            losing_trades=len(losses),
            breakeven_trades=breakeven,
            win_rate=round(len(wins) / len(trades) * 100, 2) if trades else 0,
            loss_rate=round(len(losses) / len(trades) * 100, 2) if trades else 0,
            average_win=round(sum(wins) / len(wins), 2) if wins else 0,
            average_loss=round(sum(losses) / len(losses), 2) if losses else 0,
            largest_win=round(max(wins), 2) if wins else 0,
            largest_loss=round(min(losses), 2) if losses else 0,
            profit_factor=(round(sum(wins) / abs(sum(losses)), 4) if losses else None),
            expectancy=round(net / len(trades), 2) if trades else 0,
            max_drawdown=round(max_drawdown, 2),
            max_drawdown_percent=round(max_drawdown_percent, 4),
            total_skipped_setups=len(skipped),
            total_missed_trades=len(missed),
            total_rejected_orders=sum(
                order.status is BacktestOrderStatus.BACKTEST_ORDER_REJECTED for order in orders
            ),
            total_cancelled_orders=sum(
                order.status is BacktestOrderStatus.BACKTEST_ORDER_CANCELLED for order in orders
            ),
            total_sl_limit_misses=sum(trade.sl_limit_missed for trade in trades),
            total_partial_fills=sum(
                order.status is BacktestOrderStatus.BACKTEST_ORDER_PARTIALLY_FILLED
                for order in orders
            ),
            total_no_lookahead_violations=len(violations),
            same_candle_ambiguous_count=sum(trade.same_candle_ambiguous for trade in trades),
            charges_to_gross_profit_ratio=(round(charges / gross, 4) if gross > 0 else None),
            average_charges_per_trade=(round(charges / len(trades), 2) if trades else 0),
            data_quality_average=round(
                sum(trade.data_quality_at_entry for trade in trades) / len(trades),
                2,
            )
            if trades
            else 0,
            alignment_score=alignment.timestamp_alignment_score,
            sample_validity_score=(round(len(valid) / len(trades) * 100, 2) if trades else 100),
            backtest_reliability_score=reliability_score,
        )


class BacktestReliabilityEngine:
    def calculate(
        self,
        *,
        alignment: AlignmentReport,
        data_quality: float,
        assumptions_count: int,
        invalid_count: int,
        trade_count: int,
        violation_count: int,
        fill_model: BacktestFillModel,
        ambiguous_count: int,
    ) -> BacktestReliabilityReport:
        fill_score = 40 if fill_model is BacktestFillModel.OPTIMISTIC else 90
        lookahead_score = max(0, 100 - violation_count * 40)
        validity = max(0, 100 - invalid_count / trade_count * 100) if trade_count else 100
        score = (
            alignment.timestamp_alignment_score * 0.25
            + data_quality * 0.2
            + fill_score * 0.2
            + lookahead_score * 0.2
            + validity * 0.15
            - min(20, ambiguous_count * 5)
            - min(15, assumptions_count)
        )
        score = round(max(0, min(100, score)), 2)
        status = (
            BacktestReliabilityStatus.HIGH
            if score >= 85
            else BacktestReliabilityStatus.MEDIUM
            if score >= 70
            else BacktestReliabilityStatus.LOW
            if score >= 50
            else BacktestReliabilityStatus.UNRELIABLE
        )
        warnings: list[str] = []
        if violation_count:
            warnings.append("No-lookahead violations were recorded.")
        if ambiguous_count:
            warnings.append("Same-candle ambiguity affected samples.")
        if fill_model is BacktestFillModel.OPTIMISTIC:
            warnings.append("Optimistic fills materially reduce reliability.")
        return BacktestReliabilityReport(
            reliability_status=status,
            reliability_score=score,
            data_quality_score=data_quality,
            alignment_score=alignment.timestamp_alignment_score,
            fill_realism_score=fill_score,
            no_lookahead_score=lookahead_score,
            sample_validity_score=validity,
            charges_confidence="ESTIMATED",
            assumptions_count=assumptions_count,
            critical_warnings=warnings,
            user_should_trust_results=status
            in {BacktestReliabilityStatus.HIGH, BacktestReliabilityStatus.MEDIUM},
            recommendation=(
                "Results are mechanically reliable; validate strategy logic separately."
                if score >= 70
                else "Improve execution data and assumptions before trusting results."
            ),
        )
