# Windows Development Setup

Open PowerShell from Start, Windows Terminal, or the project folder's context menu.

```powershell
cd C:\Users\ravku\Documents\PythonFiles\TradeplusPro
```

If local scripts are blocked, review and run this once yourself:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Recommended setup:

```powershell
.\scripts\setup_windows.ps1
.\scripts\doctor.ps1
.\scripts\run_tests.ps1
```

Manual environment commands, when needed:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Start the only development server:

```powershell
.\scripts\run_dev.ps1
```

Open `http://127.0.0.1:8000`; health JSON is at `http://127.0.0.1:8000/health`. Stop with
`Ctrl+C`. No API keys or real `.env` file are needed.

Phase 2 schema inspection:

```text
http://127.0.0.1:8000/api/schema/registry
http://127.0.0.1:8000/api/schema/aliases
```

Phase 3 connection inspection:

```text
http://127.0.0.1:8000/api/connection/status
http://127.0.0.1:8000/api/connection/permissions
http://127.0.0.1:8000/api/connection/instruments/status
```

The Zerodha developer-console redirect URL must exactly match
`http://127.0.0.1:8000/kite/callback`. Real credentials are optional and must never be committed.
The setup script installs maintained `requests`. The official Kite SDK is not installed because
its pinned Autobahn version failed the vulnerability audit.

Phase 4 endpoints:

```text
http://127.0.0.1:8000/api/market-data/status
http://127.0.0.1:8000/api/market-data/subscriptions
http://127.0.0.1:8000/api/market-data/latest-ticks
http://127.0.0.1:8000/api/data-health
```

Fake replay is available only in development/test settings. Live start requires a validated
session, instrument master, and explicit subscriptions.
