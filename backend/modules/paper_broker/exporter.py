"""CSV, Excel, and JSON paper-session exports."""

from __future__ import annotations

import csv
import json
from collections.abc import Iterable
from datetime import date, datetime
from pathlib import Path
from typing import Any

from backend.contracts.paper_reports import PaperExportRequest, PaperExportResult


class PaperResultsExporter:
    def __init__(self, project_root: Path, configured_folder: str) -> None:
        root = project_root.resolve()
        destination = (root / configured_folder).resolve()
        if root not in destination.parents and destination != root:
            raise ValueError("Paper report folder must stay inside the project root")
        self.destination = destination

    def export(
        self,
        request: PaperExportRequest,
        *,
        summary: dict[str, Any],
        orders: list[dict[str, Any]],
        trades: list[dict[str, Any]],
        ledger: list[dict[str, Any]],
        audit: list[dict[str, Any]],
    ) -> PaperExportResult:
        folder = self.destination / date.today().isoformat()
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        files: list[str] = []
        warnings: list[str] = []
        datasets = {
            "paper_session_summary": [summary],
            "paper_orders": orders,
            "paper_trades": trades,
            "paper_ledger": ledger,
            "paper_charges": [
                {
                    "trade_id": row.get("trade_id"),
                    "gross_pnl": row.get("gross_pnl"),
                    "charges": row.get("charges"),
                    "net_pnl": row.get("net_pnl"),
                    "mode": "PAPER",
                }
                for row in trades
            ],
            "paper_rejections": [row for row in orders if row.get("rejection_reason")],
            "paper_missed_trades": [
                row for row in orders if "MISSED" in str(row.get("status", ""))
            ],
            "paper_real_readiness": [summary.get("real_readiness", {})],
        }
        if request.include_csv:
            for name, rows in datasets.items():
                path = folder / f"{name}_{stamp}.csv"
                self._write_csv(path, rows)
                files.append(str(path))
        if request.include_json_audit:
            path = folder / f"paper_audit_log_{stamp}.json"
            path.write_text(json.dumps(audit, indent=2, default=str), encoding="utf-8")
            files.append(str(path))
        if request.include_excel:
            try:
                from openpyxl import Workbook  # type: ignore[import-untyped]

                workbook = Workbook()
                workbook.remove(workbook.active)
                sheet_map = {
                    "Summary": [summary],
                    "Trades": trades,
                    "Orders": orders,
                    "Ledger": ledger,
                    "Charges": trades,
                    "Rejected Orders": [row for row in orders if row.get("rejection_reason")],
                    "Missed Trades": [
                        row for row in orders if "MISSED" in str(row.get("status", ""))
                    ],
                    "Risk Metrics": [summary],
                    "Real Readiness": [summary.get("real_readiness", {})],
                    "Settings": [summary.get("settings", {})],
                    "Audit Log": audit,
                }
                for title, rows in sheet_map.items():
                    sheet = workbook.create_sheet(title)
                    self._append_rows(sheet, rows)
                path = folder / f"paper_full_report_{stamp}.xlsx"
                workbook.save(path)
                files.append(str(path))
            except (ImportError, OSError, ValueError, TypeError) as error:
                warnings.append(f"Excel export failed: {type(error).__name__}")
        return PaperExportResult(
            success=bool(files),
            folder=str(folder),
            files=files,
            warnings=warnings,
        )

    @staticmethod
    def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
        fields = sorted({key for row in rows for key in row}) if rows else ["mode"]
        with path.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {key: PaperResultsExporter._scalar(value) for key, value in row.items()}
                )

    @staticmethod
    def _append_rows(sheet: Any, rows: Iterable[dict[str, Any]]) -> None:
        materialized = list(rows)
        fields = sorted({key for row in materialized for key in row}) if materialized else ["mode"]
        sheet.append(fields)
        for row in materialized:
            sheet.append([PaperResultsExporter._scalar(row.get(key)) for key in fields])

    @staticmethod
    def _scalar(value: Any) -> Any:
        if isinstance(value, (dict, list, tuple)):
            return json.dumps(value, default=str, sort_keys=True)
        return value
