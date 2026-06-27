# Data Freshness Engine

The freshness engine understands Asia/Kolkata weekdays, pre-market, regular market, closing,
post-market, market-closed, weekend, and a holiday placeholder. During market hours, futures and
indices are expected to update frequently. Selected options may be accepted cautiously when LTP
is old but full-depth updates remain fresh.

Statuses distinguish fresh, acceptable, delayed, unexpected stale, closed-valid, depth-alive
illiquidity, connected-without-ticks, disconnected, timestamp fallback, API fallback, and unsafe.
Socket connection and heartbeat alone never establish freshness.
