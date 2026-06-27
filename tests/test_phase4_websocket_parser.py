import struct

from backend.modules.connection.websocket import KiteBinaryParser


def packet_frame(packet: bytes) -> bytes:
    return struct.pack(">H", 1) + struct.pack(">H", len(packet)) + packet


def test_ltp_heartbeat_and_full_depth_packet_parsing() -> None:
    assert KiteBinaryParser.parse_frame(b"\x00") == []
    ltp = struct.pack(">II", 1001, 12345)
    assert KiteBinaryParser.parse_frame(packet_frame(ltp))[0]["last_price"] == 123.45

    full = bytearray(184)
    values = [1001, 12345, 2, 12200, 1000, 100, 90, 12000, 12500, 11900, 12100]
    for index, value in enumerate(values):
        struct.pack_into(">I", full, index * 4, value)
    struct.pack_into(">I", full, 48, 5000)
    for index in range(10):
        offset = 64 + index * 12
        struct.pack_into(">I", full, offset, 10 + index)
        struct.pack_into(">I", full, offset + 4, 12200 + index)
        struct.pack_into(">H", full, offset + 8, 1)
    parsed = KiteBinaryParser.parse_frame(packet_frame(bytes(full)))[0]
    assert parsed["oi"] == 5000
    assert len(parsed["depth"]["buy"]) == 5
    assert len(parsed["depth"]["sell"]) == 5
