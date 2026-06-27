# UI Design System

Phase 11 uses a compact institutional dashboard style: left navigation, top status strip, central
workspace, right alert panel, and bottom status strip.

## Layout

- Desktop-first three-column control room.
- Responsive collapse for smaller screens.
- Sticky top and bottom status areas.
- Cards and panels for scan-friendly state.

## States

- `success`: healthy or available.
- `warning`: degraded, disconnected, pending, or review needed.
- `danger`: real trading lock, kill switch, unsafe state, or blocked action.
- `paper`: paper trading state.
- `backtest`: backtesting state.

## Accessibility

- Native buttons and links.
- Visible focus outlines.
- Semantic headings and small readable tables.
- Text labels accompany color-coded states.

## Safety language

Dangerous controls use explicit language such as "Real trading locked" and "No real order sent".
The UI avoids vague success wording for broker actions.
