# Paper Order State Machine

Orders preserve requested, validated/open, partial, filled, cancelled, rejected, modified, SL
trigger-pending, SL-limit-open, SL-limit-filled, SL-limit-missed, and recovery states.

An entry fill must create a protective SELL SL for the filled quantity before the trade is marked
protected. Partial entry quantity is protected independently of any still-pending remainder.
Only one paper trade may be active; no pyramiding, averaging down, random strike selection, or
opposite-side entry is permitted.

Only open/pending orders can be modified or cancelled. The application warns at eight
modifications and blocks after ten, stricter than Kite's documented broker ceiling of 25.
