from pathlib import Path

import pytest

from backend.contracts.market_data import FreshnessStatus
from backend.contracts.paper_orders import (
    FillSource,
    PaperFillCheckRequest,
    PaperOrderCancelRequest,
    PaperOrderModifyRequest,
    PaperOrderStatus,
    PaperTradeState,
    RealFillConfidence,
)
from tests.phase5_helpers import (
    entry_request,
    exit_request,
    phase5_services,
    set_tick,
)


def test_buy_limit_fills_using_ask_and_creates_protection(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(market, asks=((99.5, 75),))
    order = paper.submit_paper_order(entry_request(price=100))
    assert order.status is PaperOrderStatus.PAPER_ORDER_FILLED
    assert order.fill_source is FillSource.DEPTH
    assert order.real_fill_confidence is RealFillConfidence.HIGH
    assert order.average_price <= 100
    trade = paper.get_trades()[0]
    assert trade.state is PaperTradeState.TRADE_PROTECTED
    protective = paper.get_orders()[-1]
    assert protective.status is PaperOrderStatus.PAPER_SL_TRIGGER_PENDING
    assert protective.quantity == 75


def test_sell_limit_fills_using_bid_and_posts_net_pnl(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(market)
    paper.submit_paper_order(entry_request())
    set_tick(market, last_price=106, bids=((106, 75),), asks=((106.05, 75),))
    exit_order = paper.submit_paper_order(exit_request(price=105))
    assert exit_order.status is PaperOrderStatus.PAPER_EXIT_FILLED
    trade = paper.get_trades()[0]
    assert trade.state is PaperTradeState.TRADE_CLOSED
    assert trade.gross_pnl > trade.net_pnl
    assert trade.charges > 0
    assert paper.get_account().current_balance == trade.balance_after


def test_partial_fill_uses_available_depth_and_protects_filled_quantity(
    tmp_path: Path,
) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(market, asks=((100, 50),))
    order = paper.submit_paper_order(entry_request(quantity=150))
    assert order.status is PaperOrderStatus.PAPER_ORDER_PARTIALLY_FILLED
    assert order.filled_quantity == 50
    assert order.pending_quantity == 100
    assert paper.get_orders()[-1].quantity == 50
    assert paper.get_trades()[0].open_quantity == 50


def test_ltp_fallback_is_low_confidence(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    tick = set_tick(market, bids=(), asks=())
    result = paper.simulate_fill_check(PaperFillCheckRequest(order=entry_request(), tick=tick))
    assert result.fill_source is FillSource.LTP_FALLBACK
    assert result.confidence is RealFillConfidence.LOW


def test_limit_miss_can_be_modified_and_cancelled(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(market, last_price=102, asks=((102, 75),))
    order = paper.submit_paper_order(entry_request(price=100))
    assert order.status is PaperOrderStatus.PAPER_ORDER_OPEN
    modified = paper.modify_paper_order(
        PaperOrderModifyRequest(paper_order_id=order.paper_order_id, price=101)
    )
    assert modified.modifications_used == 1
    cancelled = paper.cancel_paper_order(
        PaperOrderCancelRequest(paper_order_id=order.paper_order_id)
    )
    assert cancelled.status is PaperOrderStatus.PAPER_ORDER_CANCELLED
    assert paper.get_account().blocked_premium == 0


def test_modification_warning_and_hard_stop(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(market, last_price=110, asks=((110, 75),))
    order = paper.submit_paper_order(entry_request(price=100))
    for index in range(10):
        order = paper.modify_paper_order(
            PaperOrderModifyRequest(
                paper_order_id=order.paper_order_id,
                price=100 + index * 0.05,
            )
        )
    assert order.modifications_used == 10
    assert order.notes and "warning" in order.notes.lower()
    with pytest.raises(ValueError, match="limit"):
        paper.modify_paper_order(
            PaperOrderModifyRequest(
                paper_order_id=order.paper_order_id,
                price=101,
            )
        )


def test_stale_market_data_blocks_entry(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(market, freshness=FreshnessStatus.LIVE_STALE_UNEXPECTED)
    order = paper.submit_paper_order(entry_request())
    assert order.status is PaperOrderStatus.PAPER_ORDER_REJECTED
    assert order.rejection_category == "STALE_MARKET_DATA"


@pytest.mark.parametrize(
    ("order_request", "category"),
    [
        (entry_request(quantity=76), "INVALID_LOT_QUANTITY"),
        (entry_request(price=100.03), "INVALID_TICK_SIZE"),
        (
            entry_request(
                token=9999,
                symbol="NIFTY25JUN25000CE",
            ),
            "CONTRACT_EXPIRED",
        ),
        (entry_request(side="PE"), "SELECTED_SIDE_MISMATCH"),
    ],
)
def test_contract_validation_rejections(tmp_path: Path, order_request, category: str) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(
        market,
        token=order_request.instrument_token,
        symbol=order_request.tradingsymbol,
    )
    order = paper.submit_paper_order(order_request)
    assert order.status is PaperOrderStatus.PAPER_ORDER_REJECTED
    assert order.rejection_category == category


def test_insufficient_balance_rejection_is_saved(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(1000, "Small account", True)
    set_tick(market)
    order = paper.submit_paper_order(entry_request(price=100))
    assert order.status is PaperOrderStatus.PAPER_ORDER_REJECTED
    assert order.rejection_category == "INSUFFICIENT_PAPER_BALANCE"
    assert order in paper.get_orders()
