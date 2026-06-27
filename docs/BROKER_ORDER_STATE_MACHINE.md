# Broker Order State Machine

The local flow is intent created → validation pending → validated → dry-run passed or adapter
accepted → OPEN/TRIGGER PENDING. OPEN may become partially filled, filled, modify pending,
cancel pending, cancelled, or rejected. Partial fills can receive more fills or a controlled
modify/cancel. Terminal/unknown states cannot be mutated.

Temporary Zerodha statuses are tracked rather than interpreted as fills. REJECTED and CANCELLED
are terminal. COMPLETE plus broker-confirmed filled quantity represents fill. Forbidden
transitions raise an error and require reconciliation.
