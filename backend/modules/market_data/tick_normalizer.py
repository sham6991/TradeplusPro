"""Normalize Kite/replay packets into the canonical Phase 2 tick boundary."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from backend.contracts.market_data import (
    CanonicalTick,
    DepthLevel,
    FreshnessStatus,
    MarketDataSourceMode,
)
from backend.contracts.subscriptions import SubscriptionRecord

MARKET_TZ = ZoneInfo("Asia/Kolkata")


class TickNormalizer:
    def normalize(
        self,
        raw: dict[str, Any],
        subscription: SubscriptionRecord,
        local_received_timestamp: datetime,
        *,
        source_mode: MarketDataSourceMode,
        sequence_number: int | None = None,
    ) -> CanonicalTick:
        received = self._aware(local_received_timestamp)
        exchange_timestamp = self._timestamp(raw.get("exchange_timestamp"))
        last_trade_time = self._timestamp(raw.get("last_trade_time", raw.get("last_traded_time")))
        depth = self._depth(raw.get("depth"))
        buy = depth.get("buy", ()) if depth else ()
        sell = depth.get("sell", ()) if depth else ()
        best_bid = buy[0].price if buy else self._float(raw.get("best_bid"))
        best_ask = sell[0].price if sell else self._float(raw.get("best_ask"))
        spread = best_ask - best_bid if best_bid is not None and best_ask is not None else None
        mid = (best_bid + best_ask) / 2 if best_bid is not None and best_ask is not None else None
        spread_percent = spread / mid * 100 if spread is not None and mid else None
        is_index = (subscription.instrument_type or "").upper() in {"INDEX", "INDICES"}
        fallback = exchange_timestamp is None
        return CanonicalTick(
            instrument_token=subscription.instrument_token,
            tradingsymbol=subscription.tradingsymbol,
            exchange=subscription.exchange,
            segment=subscription.segment,
            instrument_type=subscription.instrument_type,
            role=subscription.role.value,
            last_price=self._float(raw.get("last_price")),
            last_traded_quantity=self._int(
                raw.get("last_traded_quantity", raw.get("last_quantity"))
            ),
            average_traded_price=self._float(
                raw.get("average_traded_price", raw.get("average_price"))
            ),
            volume_traded=None
            if is_index
            else self._int(raw.get("volume_traded", raw.get("volume"))),
            total_buy_quantity=self._int(raw.get("total_buy_quantity", raw.get("buy_quantity"))),
            total_sell_quantity=self._int(raw.get("total_sell_quantity", raw.get("sell_quantity"))),
            oi=self._int(raw.get("oi", raw.get("open_interest"))),
            oi_day_high=self._int(raw.get("oi_day_high")),
            oi_day_low=self._int(raw.get("oi_day_low")),
            day_open=self._float(raw.get("open", self._nested(raw, "ohlc", "open"))),
            day_high=self._float(raw.get("high", self._nested(raw, "ohlc", "high"))),
            day_low=self._float(raw.get("low", self._nested(raw, "ohlc", "low"))),
            previous_close=self._float(raw.get("close", self._nested(raw, "ohlc", "close"))),
            best_bid=best_bid,
            best_ask=best_ask,
            spread=spread,
            spread_percent=spread_percent,
            depth=depth or None,
            depth_updated_at=received if depth else None,
            last_trade_time=last_trade_time,
            exchange_timestamp=exchange_timestamp,
            local_received_timestamp=received,
            source=source_mode.value,
            source_mode=source_mode,
            subscription_mode=subscription.mode.value,
            freshness_status=(
                FreshnessStatus.LOCAL_TIME_FALLBACK if fallback else FreshnessStatus.UNKNOWN
            ),
            sequence_number=sequence_number,
            quality_note=(
                "Fake replay data; not a real market quote."
                if source_mode is MarketDataSourceMode.FAKE_REPLAY
                else "Exchange timestamp missing; local receive time used."
                if fallback
                else None
            ),
        )

    @staticmethod
    def _nested(raw: dict[str, Any], key: str, child: str) -> Any:
        value = raw.get(key)
        return value.get(child) if isinstance(value, dict) else None

    @staticmethod
    def _float(value: Any) -> float | None:
        if value is None or value == "":
            return None
        parsed = float(value)
        return parsed if parsed >= 0 else None

    @staticmethod
    def _int(value: Any) -> int | None:
        if value is None or value == "":
            return None
        parsed = int(value)
        return parsed if parsed >= 0 else None

    @staticmethod
    def _aware(value: datetime) -> datetime:
        return (
            value.replace(tzinfo=MARKET_TZ) if value.tzinfo is None else value.astimezone(MARKET_TZ)
        )

    def _timestamp(self, value: Any) -> datetime | None:
        if value is None or value == "":
            return None
        if isinstance(value, datetime):
            return self._aware(value)
        try:
            parsed = datetime.fromisoformat(str(value))
        except ValueError:
            return None
        return self._aware(parsed)

    @staticmethod
    def _depth(value: Any) -> dict[str, tuple[DepthLevel, ...]]:
        if not isinstance(value, dict):
            return {}
        result: dict[str, tuple[DepthLevel, ...]] = {}
        for side in ("buy", "sell"):
            levels = value.get(side)
            if isinstance(levels, (list, tuple)):
                parsed = []
                for level in levels[:5]:
                    if not isinstance(level, dict):
                        continue
                    price = float(level.get("price") or 0)
                    quantity = int(level.get("quantity") or 0)
                    orders = int(level.get("orders") or 0)
                    if price > 0:
                        parsed.append(DepthLevel(price=price, quantity=quantity, orders=orders))
                result[side] = tuple(parsed)
        return result
