"""Controlled connection session state transitions."""

from backend.contracts.connection import ConnectionSessionState

_ALLOWED: dict[ConnectionSessionState, set[ConnectionSessionState]] = {
    ConnectionSessionState.NOT_CONFIGURED: {
        ConnectionSessionState.CREDENTIALS_SAVED,
        ConnectionSessionState.ERROR,
    },
    ConnectionSessionState.CREDENTIALS_SAVED: {
        ConnectionSessionState.LOGIN_URL_READY,
        ConnectionSessionState.LOGGED_OUT,
        ConnectionSessionState.ERROR,
    },
    ConnectionSessionState.LOGIN_URL_READY: {
        ConnectionSessionState.LOGIN_IN_PROGRESS,
        ConnectionSessionState.CALLBACK_RECEIVED,
        ConnectionSessionState.ERROR,
    },
    ConnectionSessionState.LOGIN_IN_PROGRESS: {
        ConnectionSessionState.CALLBACK_RECEIVED,
        ConnectionSessionState.ERROR,
    },
    ConnectionSessionState.CALLBACK_RECEIVED: {
        ConnectionSessionState.TOKEN_EXCHANGE_IN_PROGRESS,
        ConnectionSessionState.ERROR,
    },
    ConnectionSessionState.TOKEN_EXCHANGE_IN_PROGRESS: {
        ConnectionSessionState.CONNECTED,
        ConnectionSessionState.ERROR,
    },
    ConnectionSessionState.CONNECTED: {
        ConnectionSessionState.SESSION_VALID,
        ConnectionSessionState.SESSION_INVALID,
        ConnectionSessionState.ERROR,
    },
    ConnectionSessionState.SESSION_VALID: {
        ConnectionSessionState.SESSION_EXPIRED,
        ConnectionSessionState.SESSION_INVALID,
        ConnectionSessionState.LOGGED_OUT,
        ConnectionSessionState.ERROR,
    },
    ConnectionSessionState.SESSION_EXPIRED: {
        ConnectionSessionState.LOGIN_URL_READY,
        ConnectionSessionState.LOGGED_OUT,
    },
    ConnectionSessionState.SESSION_INVALID: {
        ConnectionSessionState.LOGIN_URL_READY,
        ConnectionSessionState.LOGGED_OUT,
    },
    ConnectionSessionState.LOGGED_OUT: {
        ConnectionSessionState.LOGIN_URL_READY,
        ConnectionSessionState.CREDENTIALS_SAVED,
        ConnectionSessionState.NOT_CONFIGURED,
    },
    ConnectionSessionState.ERROR: {
        ConnectionSessionState.LOGIN_URL_READY,
        ConnectionSessionState.CREDENTIALS_SAVED,
        ConnectionSessionState.LOGGED_OUT,
    },
}


class SessionStateMachine:
    def __init__(self, initial: ConnectionSessionState) -> None:
        self.state = initial

    def transition(self, target: ConnectionSessionState) -> ConnectionSessionState:
        if target == self.state:
            return self.state
        if target not in _ALLOWED[self.state]:
            raise ValueError(f"Invalid connection transition {self.state} -> {target}")
        self.state = target
        return self.state
