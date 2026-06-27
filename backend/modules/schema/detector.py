"""Conservative file-type detector that returns UNKNOWN instead of guessing."""

from typing import Any

from backend.contracts.schema import FileDetectionResult, FileType
from backend.modules.schema.aliases import alias_lookup, normalize_column_name
from backend.modules.schema.reports import required_fields


class CsvFileTypeDetector:
    def detect(
        self,
        columns: list[str],
        filename: str | None = None,
        sample_rows: list[dict[str, Any]] | None = None,
    ) -> FileDetectionResult:
        del sample_rows
        normalized = {normalize_column_name(column) for column in columns}
        lookup = alias_lookup()
        canonical = {field for field, aliases in lookup.items() if normalized.intersection(aliases)}
        scores = {
            FileType.CANDLE_DATA: len(
                canonical.intersection({"timestamp", "open", "high", "low", "close", "volume"})
            ),
            FileType.TICK_DATA: len(
                canonical.intersection(
                    {"last_price", "instrument_token", "exchange_timestamp", "best_bid", "best_ask"}
                )
            ),
            FileType.INSTRUMENT_MASTER: len(
                canonical.intersection(
                    {
                        "instrument_token",
                        "tradingsymbol",
                        "tick_size",
                        "lot_size",
                        "expiry",
                        "strike",
                    }
                )
            ),
            FileType.ORDER_DATA: len(
                canonical.intersection(
                    {"order_id", "trade_id", "transaction_type", "order_type", "quantity", "status"}
                )
            ),
            FileType.TRADE_RESULT_DATA: len(
                canonical.intersection(
                    {"trade_id", "entry_time", "exit_time", "gross_pnl", "net_pnl", "mode"}
                )
            ),
            FileType.FII_DII_DATA: len(
                canonical.intersection({"category", "timestamp", "buy_value", "sell_value"})
            ),
        }
        file_hint = (filename or "").casefold()
        if "instrument" in file_hint:
            scores[FileType.INSTRUMENT_MASTER] += 1
        if "order" in file_hint:
            scores[FileType.ORDER_DATA] += 1
        if "trade" in file_hint:
            scores[FileType.TRADE_RESULT_DATA] += 1
        if "fii" in file_hint or "dii" in file_hint:
            scores[FileType.FII_DII_DATA] += 1

        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        best_type, best_score = ranked[0]
        second_score = ranked[1][1]
        minimum = 4 if best_type is FileType.CANDLE_DATA else 3
        warnings: list[str] = []
        if best_score < minimum or best_score == second_score:
            best_type = FileType.UNKNOWN
            confidence = 0 if best_score == 0 else min(60, best_score * 15)
            warnings.append(
                "File type could not be determined safely; user classification required."
            )
        else:
            confidence = min(99, 45 + best_score * 9)
        required = required_fields(best_type)
        found = sorted(required.intersection(canonical))
        missing = sorted(required.difference(canonical))
        return FileDetectionResult(
            file_type=best_type,
            confidence_score=confidence,
            reason=(
                "Detected from canonical column groups and optional filename hints."
                if best_type is not FileType.UNKNOWN
                else "No unique supported schema matched with sufficient confidence."
            ),
            detected_columns=sorted(canonical),
            required_fields_found=found,
            missing_required_fields=missing,
            warnings=warnings,
        )
