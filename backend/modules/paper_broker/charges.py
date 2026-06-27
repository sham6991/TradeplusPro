"""Configurable, clearly estimated Zerodha-like option charges."""

from backend.contracts.paper_reports import PaperCharges


class PaperChargesEngine:
    """Estimate Indian option charges; this is not a broker contract note."""

    def calculate(
        self,
        *,
        buy_price: float,
        sell_price: float,
        quantity: int,
        executed_order_count: int = 2,
    ) -> PaperCharges:
        buy_turnover = buy_price * quantity
        sell_turnover = sell_price * quantity
        turnover = buy_turnover + sell_turnover
        brokerage = 20.0 * executed_order_count
        stt = sell_turnover * 0.001
        exchange = turnover * 0.0003503
        sebi = turnover * 0.000001
        gst = (brokerage + exchange + sebi) * 0.18
        stamp = buy_turnover * 0.00003
        total = brokerage + stt + exchange + sebi + gst + stamp
        return PaperCharges(
            brokerage=round(brokerage, 2),
            stt=round(stt, 2),
            exchange_transaction_charges=round(exchange, 2),
            sebi_charges=round(sebi, 2),
            gst=round(gst, 2),
            stamp_duty=round(stamp, 2),
            total_charges=round(total, 2),
        )
