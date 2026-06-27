"""Backtest summary metrics."""

from backend.contracts.common import ContractModel


class BacktestMetrics(ContractModel):
    initial_balance: float
    final_balance: float
    gross_pnl: float
    total_charges: float
    net_pnl: float
    return_percent: float
    total_trades: int
    valid_trades: int
    invalid_samples: int
    winning_trades: int
    losing_trades: int
    breakeven_trades: int
    win_rate: float
    loss_rate: float
    average_win: float
    average_loss: float
    largest_win: float
    largest_loss: float
    profit_factor: float | None
    expectancy: float
    max_drawdown: float
    max_drawdown_percent: float
    total_skipped_setups: int
    total_missed_trades: int
    total_rejected_orders: int
    total_cancelled_orders: int
    total_sl_limit_misses: int
    total_partial_fills: int
    total_no_lookahead_violations: int
    same_candle_ambiguous_count: int
    charges_to_gross_profit_ratio: float | None
    average_charges_per_trade: float
    data_quality_average: float
    alignment_score: float
    sample_validity_score: float
    backtest_reliability_score: float
