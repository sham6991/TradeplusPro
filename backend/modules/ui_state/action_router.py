"""Safe action metadata for the frontend."""

from __future__ import annotations

from typing import Any


class UiActionRouter:
    def get_action_catalog(self) -> list[dict[str, Any]]:
        return [
            {
                "action_id": "validate_session",
                "category": "SAFE_REFRESH",
                "label": "Validate Session",
                "endpoint": "/api/connection/session/validate",
                "method": "POST",
                "requires_confirmation": False,
                "real_order_action": False,
            },
            {
                "action_id": "trigger_kill_switch",
                "category": "EMERGENCY_ACTION",
                "label": "Trigger Kill Switch",
                "endpoint": "/api/broker-execution/kill-switch/trigger",
                "method": "POST",
                "requires_confirmation": True,
                "real_order_action": False,
            },
            {
                "action_id": "real_order_entry",
                "category": "REAL_LOCKED_ACTION",
                "label": "Real Entry Locked",
                "endpoint": "/api/broker-execution/real/entry",
                "method": "POST",
                "requires_confirmation": False,
                "real_order_action": True,
                "locked": True,
            },
        ]

