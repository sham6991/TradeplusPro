"""Order construction, policy, contract, price, margin, and checklist validation."""

from __future__ import annotations

import hashlib
import math
import re
from datetime import date

from app.settings import Settings
from backend.contracts.broker_execution import (
    BrokerExecutionMode,
    BrokerOrderIntent,
    BrokerOrderRequest,
    BrokerOrderRole,
    ChecklistItem,
    MarginCheckResult,
    PolicyResult,
    PreOrderSafetyChecklist,
)
from backend.contracts.market_data import CanonicalInstrument, CanonicalTick, FreshnessStatus
from backend.contracts.trade_strategy import (
    InitialSLPlan,
    Module3Instruction,
    TargetPlan,
    TradeStrategyDecision,
)
from backend.core.enums import TradeSide


class TickRoundingService:
    @staticmethod
    def nearest(value: float, tick_size: float) -> float:
        return round(round(value / tick_size) * tick_size, 10)

    @staticmethod
    def floor(value: float, tick_size: float) -> float:
        return round(math.floor((value + 1e-9) / tick_size) * tick_size, 10)

    @staticmethod
    def ceil(value: float, tick_size: float) -> float:
        return round(math.ceil((value - 1e-9) / tick_size) * tick_size, 10)


class OrderTagGenerator:
    @staticmethod
    def generate(trade_id: str, role: BrokerOrderRole) -> str:
        digest = hashlib.sha256(f"{trade_id}:{role.value}".encode()).hexdigest()[:8]
        return f"TP{role.value[:3]}{digest}".upper()[:20]


class IdempotencyKeyGenerator:
    @staticmethod
    def generate(intent: BrokerOrderIntent) -> str:
        material = "|".join(
            [
                intent.module3_instruction_id or "",
                intent.trade_id,
                str(intent.order_role),
                intent.tradingsymbol,
                intent.transaction_type,
                intent.order_type,
                str(intent.quantity),
                str(intent.price),
                str(intent.trigger_price),
            ]
        )
        return hashlib.sha256(material.encode()).hexdigest()


class DuplicateOrderGuard:
    def __init__(self) -> None:
        self.keys: set[str] = set()

    def is_duplicate(self, key: str) -> bool:
        return key in self.keys

    def record(self, key: str) -> None:
        self.keys.add(key)

    def clear(self, key: str) -> None:
        self.keys.discard(key)


class OrderPolicyEngine:
    def evaluate(self, intent: BrokerOrderIntent) -> PolicyResult:
        blocks: list[str] = []
        if intent.exchange != "NFO":
            blocks.append("Only NFO option orders are permitted.")
        if intent.product != "NRML":
            blocks.append("Only NRML product is permitted.")
        if intent.variety != "regular":
            blocks.append("Only regular variety is permitted.")
        if intent.validity != "DAY":
            blocks.append("Only DAY validity is permitted.")
        if intent.order_type in {"MARKET", "SL-M"}:
            blocks.append(f"{intent.order_type} orders are blocked.")
        allowed_shape = {
            BrokerOrderRole.ENTRY: ("BUY", "LIMIT"),
            BrokerOrderRole.PROTECTIVE_SL: ("SELL", "SL"),
            BrokerOrderRole.TARGET_EXIT: ("SELL", "LIMIT"),
            BrokerOrderRole.STRATEGY_EXIT: ("SELL", "LIMIT"),
            BrokerOrderRole.EMERGENCY_EXIT: ("SELL", "LIMIT"),
            BrokerOrderRole.SQUARE_OFF_EXIT: ("SELL", "LIMIT"),
        }
        role = BrokerOrderRole(intent.order_role)
        expected = allowed_shape[role]
        if (intent.transaction_type, intent.order_type) != expected:
            blocks.append(f"{role.value} requires {expected[0]} {expected[1]}.")
        if intent.order_type == "LIMIT" and intent.price is None:
            blocks.append("LIMIT order requires a price.")
        if intent.order_type == "SL":
            if intent.price is None or intent.trigger_price is None:
                blocks.append("SELL SL requires price and trigger_price.")
            elif intent.price >= intent.trigger_price:
                blocks.append("Long-option SELL SL limit must be below trigger.")
        return PolicyResult(
            allowed=not blocks,
            blocked=bool(blocks),
            policy_name="PHASE_9_NFO_LONG_OPTION_CONTROLLED_LIMIT",
            block_reasons=blocks,
            warnings=["MARKET, SL-M, MIS, CO, BO, AMO, iceberg, and baskets are disabled."],
        )


class BrokerContractValidator:
    def validate(
        self,
        instrument: CanonicalInstrument | None,
        side: TradeSide,
        intent: BrokerOrderIntent,
    ) -> list[str]:
        blocks: list[str] = []
        if instrument is None:
            return ["Selected contract is missing from the instrument master."]
        if instrument.instrument_key != f"{intent.exchange}:{intent.tradingsymbol}":
            blocks.append("Intent does not match the explicit selected contract.")
        if instrument.instrument_token != intent.instrument_token:
            blocks.append("Instrument token does not match tradingsymbol.")
        if instrument.exchange != "NFO" or instrument.segment != "NFO-OPT":
            blocks.append("Selected contract is not an NFO option.")
        if instrument.instrument_type not in {"CE", "PE"}:
            blocks.append("Selected contract type is not CE/PE.")
        if instrument.instrument_type != side.value:
            blocks.append("Selected contract side does not match Module 2.")
        if not instrument.is_active or instrument.is_expired:
            blocks.append("Selected contract is inactive or expired.")
        if instrument.expiry is not None and instrument.expiry < date.today():
            blocks.append("Selected contract expiry has passed.")
        if instrument.lot_size is None:
            blocks.append("Official lot size is unavailable.")
        if instrument.tick_size is None:
            blocks.append("Official tick size is unavailable.")
        return blocks


class LotSizeValidator:
    @staticmethod
    def validate(quantity: int, instrument: CanonicalInstrument | None) -> list[str]:
        if instrument is None or instrument.lot_size is None:
            return ["Lot size is unavailable."]
        if quantity <= 0 or quantity % instrument.lot_size != 0:
            return ["Quantity must be a positive official lot-size multiple."]
        return []


class PriceSanityChecker:
    @staticmethod
    def validate(
        intent: BrokerOrderIntent,
        instrument: CanonicalInstrument | None,
        tick: CanonicalTick | None,
    ) -> list[str]:
        blocks: list[str] = []
        if intent.price is None or intent.price <= 0:
            blocks.append("Order price must be positive.")
        if instrument is None or instrument.tick_size is None:
            blocks.append("Tick size is unavailable.")
        elif intent.price is not None:
            units = intent.price / instrument.tick_size
            if abs(units - round(units)) > 1e-6:
                blocks.append("Order price is not tick-size aligned.")
        if intent.order_type == "SL":
            if intent.trigger_price is None or intent.trigger_price <= 0:
                blocks.append("SL trigger must be positive.")
            elif instrument and instrument.tick_size:
                units = intent.trigger_price / instrument.tick_size
                if abs(units - round(units)) > 1e-6:
                    blocks.append("SL trigger is not tick-size aligned.")
            if (
                tick
                and tick.last_price
                and intent.trigger_price
                and tick.last_price <= intent.trigger_price
            ):
                blocks.append("Protective SL trigger is already crossed.")
        if tick and tick.last_price and intent.price:
            ratio = intent.price / tick.last_price
            if ratio > 5 or ratio < 0.2:
                blocks.append(
                    "Order price is inconsistent with selected option premium; "
                    "index/futures price substitution is suspected."
                )
        return blocks


class MarketDataExecutionGate:
    @staticmethod
    def validate(tick: CanonicalTick | None, role: BrokerOrderRole) -> list[str]:
        if tick is None or tick.last_price is None:
            return ["Selected-option market data is unavailable."]
        blocks: list[str] = []
        if tick.exchange_timestamp is None and tick.last_trade_time is None:
            blocks.append("Selected-option tick has no market timestamp.")
        if role is BrokerOrderRole.ENTRY and tick.freshness_status not in {
            FreshnessStatus.LIVE_FRESH,
            FreshnessStatus.LIVE_ACCEPTABLE,
        }:
            blocks.append(f"Entry data freshness is {tick.freshness_status.value}.")
        return blocks


class SpreadDepthExecutionGate:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def validate(
        self,
        tick: CanonicalTick | None,
        role: BrokerOrderRole,
        mode: BrokerExecutionMode,
    ) -> list[str]:
        if tick is None:
            return ["Selected-option market data is unavailable."]
        blocks: list[str] = []
        if (
            role is BrokerOrderRole.ENTRY
            and tick.spread_percent is not None
            and tick.spread_percent >= self.settings.broker_spread_danger_percent
        ):
            blocks.append("Selected-option spread is dangerous for entry.")
        depth_required = (
            role is BrokerOrderRole.ENTRY
            and self.settings.require_depth_for_real_orders
            and mode
            in {
                BrokerExecutionMode.REAL_LOCKED,
                BrokerExecutionMode.REAL_ENABLED,
            }
        )
        if depth_required and (
            not tick.depth or not tick.depth.get("buy") or not tick.depth.get("sell")
        ):
            blocks.append("Required bid/ask depth is unavailable.")
        return blocks


class MarginCheckFoundation:
    @staticmethod
    def check(intent: BrokerOrderIntent, available_margin: float | None) -> MarginCheckResult:
        required = (intent.price or 0) * intent.quantity if intent.transaction_type == "BUY" else 0
        if available_margin is None:
            return MarginCheckResult(
                checked=False,
                sufficient=intent.execution_mode is BrokerExecutionMode.DRY_RUN,
                required_margin=required,
                reason="Live broker margin was not queried; dry-run uses structural validation.",
            )
        return MarginCheckResult(
            checked=True,
            sufficient=available_margin >= required,
            required_margin=required,
            available_margin=available_margin,
            reason=(
                "Available margin covers estimated premium."
                if available_margin >= required
                else "Available margin is insufficient."
            ),
        )


class BrokerOrderBuilder:
    def build_intent(
        self,
        decision: TradeStrategyDecision,
        instruction: Module3Instruction,
        instrument: CanonicalInstrument,
        role: BrokerOrderRole,
        execution_mode: BrokerExecutionMode,
        *,
        trade_id: str,
        quantity: int | None = None,
        price: float | None = None,
        trigger_price: float | None = None,
    ) -> BrokerOrderIntent:
        tick_size = instrument.tick_size or 0.05
        planned_quantity = quantity or decision.quantity_plan
        if role is BrokerOrderRole.ENTRY:
            transaction_type, order_type = "BUY", "LIMIT"
            raw_price = price or instruction.entry_limit_price_plan
            rounded_price = (
                TickRoundingService.ceil(raw_price, tick_size) if raw_price is not None else None
            )
            trigger = None
        elif role is BrokerOrderRole.PROTECTIVE_SL:
            transaction_type, order_type = "SELL", "SL"
            sl = decision.initial_sl_plan
            raw_price = price or (sl.initial_sl_limit if isinstance(sl, InitialSLPlan) else None)
            raw_trigger = trigger_price or (
                sl.initial_sl_trigger if isinstance(sl, InitialSLPlan) else None
            )
            rounded_price = (
                TickRoundingService.floor(raw_price, tick_size) if raw_price is not None else None
            )
            trigger = (
                TickRoundingService.floor(raw_trigger, tick_size)
                if raw_trigger is not None
                else None
            )
        else:
            transaction_type, order_type = "SELL", "LIMIT"
            target = decision.target_plan
            raw_price = price or (target.primary_target if isinstance(target, TargetPlan) else None)
            if role in {BrokerOrderRole.EMERGENCY_EXIT, BrokerOrderRole.STRATEGY_EXIT}:
                raw_price = price or instruction.entry_limit_price_plan or raw_price
            rounded_price = (
                TickRoundingService.floor(raw_price, tick_size) if raw_price is not None else None
            )
            trigger = None
        return BrokerOrderIntent(
            source_decision_id=decision.decision_id,
            module3_instruction_id=instruction.instruction_id,
            trade_id=trade_id,
            side=decision.selected_side,
            order_role=role,
            intended_action=instruction.intended_action,
            tradingsymbol=instrument.tradingsymbol,
            instrument_token=instrument.instrument_token,
            exchange=instrument.exchange,
            segment=instrument.segment,
            instrument_type=instrument.instrument_type,
            transaction_type=transaction_type,
            order_type=order_type,
            quantity=planned_quantity,
            price=rounded_price,
            trigger_price=trigger,
            tag=OrderTagGenerator.generate(trade_id, role),
            source_mode=str(decision.source_mode),
            execution_mode=execution_mode,
            dry_run_only=execution_mode is not BrokerExecutionMode.REAL_ENABLED,
            urgency=str(instruction.urgency),
            timeout_seconds=instruction.timeout_seconds,
            max_modifications=(
                instruction.max_entry_modifications
                if role is BrokerOrderRole.ENTRY
                else instruction.max_exit_modifications
            ),
            reason_summary=instruction.reason_summary,
        )

    @staticmethod
    def build_request(
        intent: BrokerOrderIntent,
        checklist: PreOrderSafetyChecklist,
    ) -> BrokerOrderRequest:
        key = IdempotencyKeyGenerator.generate(intent)
        tag = intent.tag or OrderTagGenerator.generate(
            intent.trade_id, BrokerOrderRole(intent.order_role)
        )
        if not re.fullmatch(r"[A-Za-z0-9]{1,20}", tag):
            raise ValueError("Order tag must be alphanumeric and at most 20 characters.")
        return BrokerOrderRequest(
            idempotency_key=key,
            intent_id=intent.intent_id,
            trade_id=intent.trade_id,
            order_role=BrokerOrderRole(intent.order_role),
            tradingsymbol=intent.tradingsymbol,
            exchange=intent.exchange,
            transaction_type=intent.transaction_type,
            order_type=intent.order_type,
            product=intent.product,
            variety=intent.variety,
            quantity=intent.quantity,
            price=intent.price,
            trigger_price=intent.trigger_price,
            validity=intent.validity,
            tag=tag,
            source_mode=str(intent.source_mode),
            execution_mode=intent.execution_mode,
            dry_run_only=intent.dry_run_only,
            safety_checklist_id=checklist.checklist_id,
        )


class PreOrderChecklistEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.contracts = BrokerContractValidator()
        self.lots = LotSizeValidator()
        self.policy = OrderPolicyEngine()
        self.data = MarketDataExecutionGate()
        self.spread = SpreadDepthExecutionGate(settings)

    def evaluate(
        self,
        intent: BrokerOrderIntent,
        decision: TradeStrategyDecision,
        instrument: CanonicalInstrument | None,
        tick: CanonicalTick | None,
        *,
        duplicate: bool,
        active_trade_conflict: bool,
        kill_switch_triggered: bool,
        available_margin: float | None,
        connection_session_valid: bool,
    ) -> tuple[PreOrderSafetyChecklist, MarginCheckResult]:
        role = BrokerOrderRole(intent.order_role)
        policy = self.policy.evaluate(intent)
        contract_blocks = self.contracts.validate(instrument, decision.selected_side, intent)
        lot_blocks = self.lots.validate(intent.quantity, instrument)
        price_blocks = PriceSanityChecker.validate(intent, instrument, tick)
        data_blocks = self.data.validate(tick, role)
        spread_blocks = self.spread.validate(tick, role, intent.execution_mode)
        margin = MarginCheckFoundation.check(intent, available_margin)
        checks = [
            ChecklistItem(
                check="MODULE_2_INSTRUCTION",
                passed=bool(
                    intent.module3_instruction_id
                    and decision.trade_allowed
                    and decision.thesis_valid
                ),
                reason="Valid Module 2 decision and instruction are mandatory.",
            ),
            ChecklistItem(
                check="ORDER_POLICY",
                passed=policy.allowed,
                reason="; ".join(policy.block_reasons) or "Controlled order policy passed.",
            ),
            ChecklistItem(
                check="CONTRACT",
                passed=not contract_blocks,
                reason="; ".join(contract_blocks) or "Selected contract passed.",
            ),
            ChecklistItem(
                check="LOT_SIZE",
                passed=not lot_blocks,
                reason="; ".join(lot_blocks) or "Quantity is a lot-size multiple.",
            ),
            ChecklistItem(
                check="PRICE_TICK_SANITY",
                passed=not price_blocks,
                reason="; ".join(price_blocks) or "Price and trigger are sane.",
            ),
            ChecklistItem(
                check="MARKET_DATA",
                passed=not data_blocks,
                reason="; ".join(data_blocks) or "Market data gate passed.",
            ),
            ChecklistItem(
                check="SPREAD_DEPTH",
                passed=not spread_blocks,
                reason="; ".join(spread_blocks) or "Spread/depth gate passed.",
            ),
            ChecklistItem(
                check="MARGIN_FOUNDATION",
                passed=margin.sufficient,
                required=intent.margin_check_required,
                reason=margin.reason,
            ),
            ChecklistItem(
                check="DUPLICATE_GUARD",
                passed=not duplicate,
                reason="Duplicate idempotency key blocked." if duplicate else "No duplicate.",
            ),
            ChecklistItem(
                check="ONE_ACTIVE_TRADE",
                passed=not active_trade_conflict or role is not BrokerOrderRole.ENTRY,
                reason=(
                    "Second active trade is blocked."
                    if active_trade_conflict and role is BrokerOrderRole.ENTRY
                    else "No active-trade conflict."
                ),
            ),
            ChecklistItem(
                check="KILL_SWITCH",
                passed=not kill_switch_triggered,
                reason="Kill switch blocks orders."
                if kill_switch_triggered
                else "Kill switch armed.",
            ),
            ChecklistItem(
                check="BROKER_SESSION",
                passed=(
                    connection_session_valid
                    or intent.execution_mode
                    in {BrokerExecutionMode.DRY_RUN, BrokerExecutionMode.FAKE_BROKER}
                ),
                reason=(
                    "Session valid or non-network execution mode."
                    if connection_session_valid
                    or intent.execution_mode
                    in {BrokerExecutionMode.DRY_RUN, BrokerExecutionMode.FAKE_BROKER}
                    else "Valid broker session required."
                ),
            ),
            ChecklistItem(
                check="REAL_PHASE_GATE",
                passed=intent.execution_mode is not BrokerExecutionMode.REAL_ENABLED,
                reason=(
                    "Real execution is locked in Phase 9."
                    if intent.execution_mode is BrokerExecutionMode.REAL_ENABLED
                    else "Non-real execution mode."
                ),
            ),
        ]
        blocks = [item.reason for item in checks if item.required and not item.passed]
        return (
            PreOrderSafetyChecklist(
                execution_mode=intent.execution_mode,
                items=checks,
                final_allowed=not blocks,
                real_execution_allowed=False,
                block_reasons=blocks,
                warnings=policy.warnings,
            ),
            margin,
        )
