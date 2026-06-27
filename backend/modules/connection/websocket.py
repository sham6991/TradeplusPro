"""Module 7-owned Kite WebSocket client and documented binary packet parser."""

from __future__ import annotations

import json
import struct
import threading
from collections.abc import Callable
from datetime import datetime
from typing import Any, Protocol
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from websockets.sync.client import connect

MARKET_TZ = ZoneInfo("Asia/Kolkata")
TickCallback = Callable[[list[dict[str, Any]]], None]
EventCallback = Callable[[], None]
ErrorCallback = Callable[[str], None]


class MarketTickerClient(Protocol):
    def start(
        self,
        on_ticks: TickCallback,
        *,
        on_connect: EventCallback | None = None,
        on_close: EventCallback | None = None,
        on_error: ErrorCallback | None = None,
    ) -> None: ...

    def stop(self) -> None: ...

    def subscribe(self, tokens: list[int]) -> None: ...

    def unsubscribe(self, tokens: list[int]) -> None: ...

    def set_mode(self, mode: str, tokens: list[int]) -> None: ...

    @property
    def connected(self) -> bool: ...


class KiteBinaryParser:
    @classmethod
    def parse_frame(cls, frame: bytes) -> list[dict[str, Any]]:
        if len(frame) <= 1:
            return []
        if len(frame) < 4:
            return []
        packet_count = struct.unpack_from(">H", frame, 0)[0]
        offset = 2
        packets: list[dict[str, Any]] = []
        for _ in range(packet_count):
            if offset + 2 > len(frame):
                break
            length = struct.unpack_from(">H", frame, offset)[0]
            offset += 2
            packet = frame[offset : offset + length]
            offset += length
            parsed = cls.parse_packet(packet)
            if parsed is not None:
                packets.append(parsed)
        return packets

    @classmethod
    def parse_packet(cls, packet: bytes) -> dict[str, Any] | None:
        if len(packet) not in {8, 28, 32, 44, 184}:
            return None
        token = cls._u32(packet, 0)
        divisor = cls._price_divisor(token)
        result: dict[str, Any] = {
            "instrument_token": token,
            "last_price": cls._u32(packet, 4) / divisor,
        }
        if len(packet) == 8:
            return result
        if len(packet) in {28, 32}:
            result.update(
                {
                    "high": cls._u32(packet, 8) / divisor,
                    "low": cls._u32(packet, 12) / divisor,
                    "open": cls._u32(packet, 16) / divisor,
                    "close": cls._u32(packet, 20) / divisor,
                    "change": cls._i32(packet, 24) / divisor,
                    "is_index": True,
                }
            )
            if len(packet) == 32:
                result["exchange_timestamp"] = cls._epoch(cls._u32(packet, 28))
            return result
        result.update(
            {
                "last_traded_quantity": cls._u32(packet, 8),
                "average_traded_price": cls._u32(packet, 12) / divisor,
                "volume_traded": cls._u32(packet, 16),
                "total_buy_quantity": cls._u32(packet, 20),
                "total_sell_quantity": cls._u32(packet, 24),
                "open": cls._u32(packet, 28) / divisor,
                "high": cls._u32(packet, 32) / divisor,
                "low": cls._u32(packet, 36) / divisor,
                "close": cls._u32(packet, 40) / divisor,
            }
        )
        if len(packet) == 184:
            result.update(
                {
                    "last_trade_time": cls._epoch(cls._u32(packet, 44)),
                    "oi": cls._u32(packet, 48),
                    "oi_day_high": cls._u32(packet, 52),
                    "oi_day_low": cls._u32(packet, 56),
                    "exchange_timestamp": cls._epoch(cls._u32(packet, 60)),
                    "depth": cls._depth(packet[64:184], divisor),
                }
            )
        return result

    @classmethod
    def _depth(cls, payload: bytes, divisor: float) -> dict[str, list[dict[str, int | float]]]:
        buy: list[dict[str, int | float]] = []
        sell: list[dict[str, int | float]] = []
        for index in range(10):
            offset = index * 12
            quantity = cls._u32(payload, offset)
            price = cls._u32(payload, offset + 4) / divisor
            orders = struct.unpack_from(">H", payload, offset + 8)[0]
            level = {"quantity": quantity, "price": price, "orders": orders}
            (buy if index < 5 else sell).append(level)
        return {"buy": buy, "sell": sell}

    @staticmethod
    def _u32(payload: bytes, offset: int) -> int:
        return int(struct.unpack_from(">I", payload, offset)[0])

    @staticmethod
    def _i32(payload: bytes, offset: int) -> int:
        return int(struct.unpack_from(">i", payload, offset)[0])

    @staticmethod
    def _price_divisor(token: int) -> float:
        return 10_000_000.0 if token & 0xFF == 3 else 100.0

    @staticmethod
    def _epoch(value: int) -> datetime | None:
        return datetime.fromtimestamp(value, tz=MARKET_TZ) if value > 0 else None


class KiteWebSocketClient:
    """Small bounded sync client. Credentials never leave Module 7."""

    def __init__(self, api_key: str, access_token: str) -> None:
        query = urlencode({"api_key": api_key, "access_token": access_token})
        self._uri = f"wss://ws.kite.trade?{query}"
        self._connection: Any | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._send_lock = threading.Lock()
        self._connected = False
        self._callbacks: (
            tuple[
                TickCallback,
                EventCallback | None,
                EventCallback | None,
                ErrorCallback | None,
            ]
            | None
        ) = None

    @property
    def connected(self) -> bool:
        return self._connected

    def start(
        self,
        on_ticks: TickCallback,
        *,
        on_connect: EventCallback | None = None,
        on_close: EventCallback | None = None,
        on_error: ErrorCallback | None = None,
    ) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._callbacks = (on_ticks, on_connect, on_close, on_error)
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run,
            name="tradeplus-kite-websocket",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        connection = self._connection
        if connection is not None:
            connection.close()
        self._connected = False

    def subscribe(self, tokens: list[int]) -> None:
        self._send({"a": "subscribe", "v": tokens})

    def unsubscribe(self, tokens: list[int]) -> None:
        self._send({"a": "unsubscribe", "v": tokens})

    def set_mode(self, mode: str, tokens: list[int]) -> None:
        if mode not in {"ltp", "quote", "full"}:
            raise ValueError("Unsupported Kite WebSocket mode")
        self._send({"a": "mode", "v": [mode, tokens]})

    def _run(self) -> None:
        callbacks = self._callbacks
        if callbacks is None:
            return
        on_ticks, on_connect, on_close, on_error = callbacks
        try:
            with connect(
                self._uri,
                compression=None,
                open_timeout=10,
                ping_interval=20,
                ping_timeout=20,
                max_size=2 * 1024 * 1024,
                max_queue=(32, 8),
            ) as websocket:
                self._connection = websocket
                self._connected = True
                if on_connect:
                    on_connect()
                for message in websocket:
                    if self._stop.is_set():
                        break
                    if isinstance(message, bytes):
                        ticks = KiteBinaryParser.parse_frame(message)
                        if ticks:
                            on_ticks(ticks)
                    # Text order updates/errors are intentionally not processed in Phase 4.
        except Exception as error:
            if on_error:
                on_error(f"{type(error).__name__}: WebSocket connection failed")
        finally:
            self._connection = None
            self._connected = False
            if on_close:
                on_close()

    def _send(self, payload: dict[str, object]) -> None:
        connection = self._connection
        if connection is None or not self._connected:
            raise RuntimeError("Kite WebSocket is not connected")
        with self._send_lock:
            connection.send(json.dumps(payload, separators=(",", ":")))


class FakeMarketTickerClient:
    def __init__(self) -> None:
        self._connected = False
        self.subscribed_tokens: set[int] = set()
        self.modes: dict[int, str] = {}
        self._on_ticks: TickCallback | None = None
        self._on_connect: EventCallback | None = None
        self._on_close: EventCallback | None = None

    @property
    def connected(self) -> bool:
        return self._connected

    def start(
        self,
        on_ticks: TickCallback,
        *,
        on_connect: EventCallback | None = None,
        on_close: EventCallback | None = None,
        on_error: ErrorCallback | None = None,
    ) -> None:
        del on_error
        self._on_ticks = on_ticks
        self._on_connect = on_connect
        self._on_close = on_close
        self._connected = True
        if on_connect:
            on_connect()

    def stop(self) -> None:
        self._connected = False
        if self._on_close:
            self._on_close()

    def subscribe(self, tokens: list[int]) -> None:
        if not self._connected:
            raise RuntimeError("Fake ticker is disconnected")
        self.subscribed_tokens.update(tokens)

    def unsubscribe(self, tokens: list[int]) -> None:
        self.subscribed_tokens.difference_update(tokens)

    def set_mode(self, mode: str, tokens: list[int]) -> None:
        for token in tokens:
            self.modes[token] = mode

    def emit(self, packets: list[dict[str, Any]]) -> None:
        if self._on_ticks:
            self._on_ticks(packets)
