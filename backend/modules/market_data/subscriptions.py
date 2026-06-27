"""Explicit, role-aware market-data subscription registry."""

from __future__ import annotations

from datetime import datetime
from threading import RLock

from backend.contracts.market_data import FreshnessStatus, MarketDataSourceMode
from backend.contracts.subscriptions import (
    SubscriptionMode,
    SubscriptionRecord,
    SubscriptionRole,
    SubscriptionStatus,
)
from backend.core.time_utils import utc_now


class SubscriptionManager:
    REQUIRED_ROLES = {
        SubscriptionRole.NIFTY_FUTURES_PRIMARY,
        SubscriptionRole.NIFTY_SPOT_CONFIRMATION,
        SubscriptionRole.SELECTED_CE,
        SubscriptionRole.SELECTED_PE,
    }

    def __init__(self) -> None:
        self._records: dict[int, SubscriptionRecord] = {}
        self._active_trade_token: int | None = None
        self._lock = RLock()

    def list_subscriptions(self) -> list[SubscriptionRecord]:
        with self._lock:
            return list(self._records.values())

    def get_subscription(self, token: int) -> SubscriptionRecord | None:
        with self._lock:
            return self._records.get(token)

    def get_subscription_by_role(self, role: SubscriptionRole) -> list[SubscriptionRecord]:
        with self._lock:
            return [record for record in self._records.values() if record.role is role]

    def register_subscription(self, record: SubscriptionRecord) -> SubscriptionRecord:
        with self._lock:
            existing = self._records.get(record.instrument_token)
            if existing and existing.role is SubscriptionRole.ACTIVE_TRADE_OPTION:
                raise ValueError("Active trade instrument is locked")
            self._records[record.instrument_token] = record.model_copy(
                update={"updated_at": utc_now()}
            )
            return self._records[record.instrument_token]

    def update_subscription_mode(self, token: int, mode: SubscriptionMode) -> SubscriptionRecord:
        return self._update(
            token,
            mode=mode,
            last_mode_set_time=utc_now(),
            subscription_status=SubscriptionStatus.MODE_SET,
        )

    def mark_subscribed(self, token: int) -> SubscriptionRecord:
        return self._update(
            token,
            subscribed=True,
            subscription_status=SubscriptionStatus.SUBSCRIBED,
        )

    def mark_active(self, token: int, timestamp: datetime) -> SubscriptionRecord:
        return self._update(
            token,
            subscribed=True,
            subscription_status=SubscriptionStatus.ACTIVE,
            last_tick_time=timestamp,
        )

    def mark_unsubscribed(self, token: int) -> SubscriptionRecord:
        if self._active_trade_token == token:
            raise ValueError("Active trade instrument cannot be unsubscribed")
        return self._update(
            token,
            subscribed=False,
            subscription_status=SubscriptionStatus.UNSUBSCRIBED,
        )

    def mark_failed(self, token: int, reason: str) -> SubscriptionRecord:
        return self._update(
            token,
            subscribed=False,
            subscription_status=SubscriptionStatus.FAILED,
            reason=reason,
        )

    def update_last_tick(
        self,
        token: int,
        timestamp: datetime,
        *,
        freshness: FreshnessStatus,
        quality_score: float,
        source_mode: MarketDataSourceMode,
    ) -> SubscriptionRecord:
        return self._update(
            token,
            subscribed=True,
            subscription_status=SubscriptionStatus.ACTIVE,
            last_tick_time=timestamp,
            freshness_status=freshness,
            data_quality_score=quality_score,
            source_mode=source_mode,
        )

    def validate_required_subscriptions(self) -> tuple[bool, list[str]]:
        roles = {
            record.role
            for record in self.list_subscriptions()
            if record.subscription_status is SubscriptionStatus.ACTIVE
        }
        missing = sorted(role.value for role in self.REQUIRED_ROLES - roles)
        return not missing, [f"Missing active subscription: {role}" for role in missing]

    def build_zerodha_subscribe_request(self) -> dict[SubscriptionMode, list[int]]:
        grouped: dict[SubscriptionMode, list[int]] = {mode: [] for mode in SubscriptionMode}
        for record in self.list_subscriptions():
            if record.subscription_status not in {
                SubscriptionStatus.UNSUBSCRIBED,
                SubscriptionStatus.BLOCKED,
            }:
                grouped[record.mode].append(record.instrument_token)
        return grouped

    def mark_reconnect_pending(self) -> None:
        with self._lock:
            for token, record in self._records.items():
                self._records[token] = record.model_copy(
                    update={
                        "subscribed": False,
                        "subscription_status": SubscriptionStatus.PENDING,
                        "reason": "Resubscription required after reconnect.",
                        "updated_at": utc_now(),
                    }
                )

    def clear_unused_subscriptions(self) -> int:
        with self._lock:
            removable = [
                token
                for token, record in self._records.items()
                if not record.subscribed and token != self._active_trade_token
            ]
            for token in removable:
                del self._records[token]
            return len(removable)

    def lock_active_trade_instrument(self, token: int, tradingsymbol: str) -> None:
        record = self.get_subscription(token)
        if record is None or record.tradingsymbol != tradingsymbol:
            raise ValueError("Active trade subscription does not match")
        self._active_trade_token = token
        self._update(token, role=SubscriptionRole.ACTIVE_TRADE_OPTION)

    def unlock_active_trade_instrument_if_safe(self, *, no_active_trade: bool) -> bool:
        if not no_active_trade:
            return False
        self._active_trade_token = None
        return True

    def _update(self, token: int, **updates: object) -> SubscriptionRecord:
        with self._lock:
            record = self._records.get(token)
            if record is None:
                raise KeyError(f"Subscription token {token} is not registered")
            updates["updated_at"] = utc_now()
            self._records[token] = record.model_copy(update=updates)
            return self._records[token]
