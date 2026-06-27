from __future__ import annotations

from tools.devils_audit import api_truth


def test_api_truth_audit_has_no_critical_findings() -> None:
    result = api_truth()

    assert result["summary"]["CRITICAL"] == 0
    endpoints = {row["endpoint"]: row for row in result["endpoints"]}
    assert endpoints["/api/status"]["http_status"] == 200
    assert endpoints["/api/ui/dashboard"]["api_response_shape_valid"] is True
    assert endpoints["/api/real-mode/status"]["data_present"] is True


def test_disconnected_zerodha_does_not_report_live_ready() -> None:
    result = api_truth()
    market = next(
        row for row in result["endpoints"] if row["endpoint"] == "/api/market-data/status"
    )

    assert market["http_status"] == 200
    assert not any(
        "Disconnected Zerodha shown as LIVE READY" in item["title"] for item in result["findings"]
    )
