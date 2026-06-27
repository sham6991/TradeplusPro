"""Safe report file listing for UI reports page."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from backend.contracts.dashboard import ReportFile
from backend.core.time_utils import utc_now


class UiReportFileManager:
    def __init__(self, root: Path | None = None) -> None:
        self._root = root or Path.cwd()
        self._folders = {
            "paper": self._root / "reports" / "paper_trading",
            "backtest": self._root / "reports" / "backtesting",
            "exports": self._root / "reports",
        }

    def list_reports(self, limit: int = 50) -> list[ReportFile]:
        reports: list[ReportFile] = []
        for category, folder in self._folders.items():
            if not folder.exists():
                continue
            for path in folder.rglob("*"):
                if not path.is_file():
                    continue
                stat = path.stat()
                reports.append(
                    ReportFile(
                        name=path.name,
                        path=str(path.relative_to(self._root)),
                        category=category,
                        size_bytes=stat.st_size,
                        modified_at=datetime.fromtimestamp(stat.st_mtime, tz=UTC),
                    )
                )
        return sorted(reports, key=lambda item: item.modified_at or utc_now(), reverse=True)[
            :limit
        ]
