# System Architecture — VoteDin

## 1. High-Level Architecture

VoteDin follows a layered monolithic Django architecture packaged for Windows Desktop execution via **PyWebView** and LAN multi-computer operation via **Waitress WSGI**.

```mermaid
flowchart LR
    subgraph ClientPCs["LAN Client Computers (Zero Direct DB Access)"]
        C1["Desktop Client PC 1<br/>(client_launcher.py / PyWebView)"]
        C2["Desktop Client PC 2<br/>(client_launcher.py / PyWebView)"]
        C3["LAN Browser Client<br/>(Edge / Chrome)"]
    end

    subgraph ServerPC["Central Election Server PC (Windows)"]
        W["Waitress WSGI Server<br/>0.0.0.0:8000"]
        MW["Django Middleware<br/>Security, WhiteNoise, CSRF, Auth, Theme/Lang"]
        SVC["Domain Services<br/>EligibilityService, VotingService,<br/>ResultService, BackupService"]
        ORM["Django ORM"]
        DB[("SQLite Database<br/>db.sqlite3 (Local Disk Only)")]
        BK[("Backups Directory<br/>backups/ (Outside Media/Static)")]
    end

    C1 -->|"HTTP over LAN"| W
    C2 -->|"HTTP over LAN"| W
    C3 -->|"HTTP over LAN"| W
    W --> MW --> SVC --> ORM --> DB
    SVC -->|"sqlite3.backup()"| BK
```

---

## 2. Deployment Modes

1. **Local All-in-One Desktop Mode (`desktop_launcher.py` / `start_desktop.bat`)**
   - Starts an embedded Waitress WSGI server bound to `127.0.0.1` inside a background thread.
   - Polls `/health/` until ready, then opens a native PyWebView window.
   - Cleanly shuts down the embedded server when the window closes.
2. **Central LAN Server Mode (`server_launcher.py` / `start_server.bat`)**
   - Applies pending migrations and executes an automatic timestamped SQLite backup (outside `static/` and `media/`).
   - Detects and prints the machine's LAN IPv4 address(es) and serves Django via multi-threaded **Waitress** on `0.0.0.0:8000`.
3. **LAN Desktop Client Mode (`client_launcher.py` / `start_client.bat`)**
   - Connects solely over HTTP to the central server URL (`--url http://<SERVER_IP>:8000` or `VOTEDIN_LAN_SERVER_URL`).
   - Checks `/health/` before loading the app; if unreachable, displays an interactive connection troubleshooting UI.
   - Never launches a local database or touches `db.sqlite3`.

---

## 3. Application Layering

- **Presentation Layer:** Server-rendered Django Templates + local offline Bootstrap 5.3.3, Bootstrap Icons 1.11.3, Chart.js 4.4.7, and the custom *Midnight Election* CSS design system (`votedin.css`).
- **Localization & Theme Layer:** `PreferencesMiddleware` + `core.translations` providing instantaneous persistent English/Bangla switching and Dark/Light themes without external OS binaries.
- **Authorization Layer:** Strict server-side role decorators (`@super_admin_required`, `@admin_required`, `@staff_portal_required`, `@voter_required`) and per-election ownership checks (`can_manage_election`, `can_observe_election`).
- **Business Logic Services:**
  - `EligibilityService`: Evaluates mandatory gates + AND/OR structured rules + custom condition clauses + manual voter lists.
  - `VotingService`: Atomic transactional ballot casting with live eligibility re-checks, DB uniqueness enforcement, and secret ballot separation.
  - `ResultService`: Plurality, Multiple-Choice, and full multi-round **Instant-Runoff Voting (IRV)** tallying with CSV and ReportLab PDF exports.
  - `BackupService`: Safe online `sqlite3.Connection.backup()` with `PRAGMA integrity_check` and SHA-256 verification.
