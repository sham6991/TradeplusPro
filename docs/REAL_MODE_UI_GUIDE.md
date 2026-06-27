# Phase 12 Real Mode UI Guide

The Control Room remains a thin UI. Browser code renders backend state and blocked reasons; it does
not call Kite, decide trades, create orders, modify orders, cancel orders, or store secrets.

Important surfaces:

- `/api/ui/app-shell`: top/bottom status, navigation, right panel.
- `/api/ui/dashboard`: module cards, including `real_mode`.
- `/api/ui/real-mode-readiness`: computed real-mode lock/allow state.
- `/api/real-mode/status`: canonical runtime state.

Blocked actions explain why through `real_order_block_reason` and `real_order_block_reasons`.
