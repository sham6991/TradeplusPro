"""Reproducible CSV, Excel, and JSON backtest reports."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path
from typing import Any

from backend.contracts.backtest_reports import BacktestExportResult


class BacktestReportExporter:
    def __init__(self, project_root: Path, configured_folder: str) -> None:
        root = project_root.resolve()
        destination = (root / configured_folder).resolve()
        if destination != root and root not in destination.parents:
            raise ValueError("Backtest report folder must stay inside project root.")
        self.destination = destination

    def export(self, backtest_id: str, payload: dict[str, Any]) -> BacktestExportResult:
        folder = self.destination / date.today().isoformat() / backtest_id
        folder.mkdir(parents=True, exist_ok=True)
        datasets = {
            "backtest_summary": [payload["session"]],
            "backtest_metrics": [payload["metrics"]],
            "backtest_trades": payload["trades"],
            "backtest_orders": payload["orders"],
            "backtest_equity_curve": payload["equity_curve"],
            "backtest_skipped_setups": payload["skipped_setups"],
            "backtest_missed_trades": payload["missed_trades"],
            "backtest_invalid_samples": payload["invalid_samples"],
            "backtest_no_lookahead_violations": payload["violations"],
            "backtest_assumptions": payload["assumptions"],
            "backtest_reliability": [payload["reliability"]],
        }
        files: list[str] = []
        warnings: list[str] = []
        for name, rows in datasets.items():
            path = folder / f"{name}.csv"
            self._write_csv(path, rows)
            files.append(str(path))
        for name, value in {
            "backtest_audit_log.json": payload.get("audit", []),
            "backtest_config_snapshot.json": payload["session"]["config_snapshot"],
        }.items():
            path = folder / name
            path.write_text(json.dumps(value, indent=2, default=str), encoding="utf-8")
            files.append(str(path))
        try:
            from openpyxl import Workbook  # type: ignore[import-untyped]

            workbook = Workbook()
            workbook.remove(workbook.active)
            sheets = {
                "Summary": [payload["session"]],
                "Metrics": [payload["metrics"]],
                "Trades": payload["trades"],
                "Orders": payload["orders"],
                "Equity Curve": payload["equity_curve"],
                "Drawdown": payload["equity_curve"],
                "Skipped Setups": payload["skipped_setups"],
                "Missed Trades": payload["missed_trades"],
                "Invalid Samples": payload["invalid_samples"],
                "No-Lookahead Violations": payload["violations"],
                "Assumptions": payload["assumptions"],
                "Reliability": [payload["reliability"]],
                "Settings": [payload["session"]["config_snapshot"]],
                "Audit Log": payload.get("audit", []),
            }
            for title, rows in sheets.items():
                sheet = workbook.create_sheet(title)
                self._append_rows(sheet, rows)
            path = folder / "backtest_full_report.xlsx"
            workbook.save(path)
            files.append(str(path))
        except (ImportError, OSError, TypeError, ValueError) as error:
            warnings.append(f"Excel export failed: {type(error).__name__}")
        return BacktestExportResult(
            success=bool(files), folder=str(folder), files=files, warnings=warnings
        )

    @staticmethod
    def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
        fields = sorted({key for row in rows for key in row}) if rows else ["mode"]
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {key: BacktestReportExporter._scalar(value) for key, value in row.items()}
                )

    @staticmethod
    def _append_rows(sheet: Any, rows: list[dict[str, Any]]) -> None:
        fields = sorted({key for row in rows for key in row}) if rows else ["mode"]
        sheet.append(fields)
        for row in rows:
            sheet.append([BacktestReportExporter._scalar(row.get(key)) for key in fields])

    @staticmethod
    def _scalar(value: Any) -> Any:
        if isinstance(value, (dict, list, tuple)):
            return json.dumps(value, default=str, sort_keys=True)
        return value
