# VoteDin — Online Custom Voting System (Bangladesh Civic Edition)

**VoteDin** is a complete, database-driven, role-based **Windows Desktop Application (`.exe` / PyWebView)** and **LAN Network Voting Platform** built for the **SDP 2 Academic Project**.

Designed with an official **Bangladesh Government Civic Palette** (Flag Green `#006A4E`, Deep Emerald `#004D38`, Crimson `#F42A41`, Brass Gold `#D4A843`), VoteDin lets universities, departments, classes, and organizations create custom elections, verify voter identities, enforce dynamic backend eligibility rules, conduct secret-ballot voting, and generate official reports — with **bilingual English & Bangla guides** built right into every screen so anyone can operate and explain it effortlessly.

---

## Key Features

- **Standalone Windows `.exe` (`dist\VoteDin\VoteDin.exe`):** Click-to-open desktop application that runs on any Windows PC without requiring Python installation. Automatically initializes `.env`, migrates SQLite, and creates an initial `superadmin` on first launch if no database exists.
- **Desktop + Browser + Central LAN Architecture:**
  - Local Browser (`start_browser.bat`)
  - Native Desktop (`start_desktop.bat` / `VoteDin.exe`, automatically reuses port `8000` if already running)
  - Central LAN Server (`start_server.bat` via Waitress WSGI) + LAN Client (`start_client.bat`) — client PCs never touch `db.sqlite3`.
- **Tap-to-Login (Presentation Mode) & Saved Users:**
  - One-tap sign-in cards for **Super Admin**, **Admin**, **Demo Voter**, and **Saved Users** when `DEMO_QUICK_LOGIN=True` in `.env` (no passwords stored in HTML, JS, or `localStorage`).
  - Set `DEMO_QUICK_LOGIN=False` in `.env` for production password enforcement.
- **Built-In Bilingual Presenter Guides (EN & বাংলা):** Every admin and voter page includes an expandable **Guide / Explain** box in English and Bangla so features are easy to understand and explain during presentations.
- **Live Countdown Timers & 30-Second Auto-Refresh:** Real-time countdown timers on active/upcoming elections and the voting booth, plus lightweight background dashboard polling.
- **Beginner-Friendly Banglish Code Documentation:** Key Django modules, views, services, middleware, and security guards include clear Banglish comments explaining *how* they work and *common beginner mistakes to avoid*.
- **Five Server-Enforced Roles:** `Super Admin`, `Admin`, `Manager` (assigned elections only), `Judge / Observer` (read-only), and `Voter`.
- **Dynamic Eligibility Engine & Secret Ballot Separation:** Backend `AND`/`OR` rules, `BallotParticipation` vs. `AnonymousVote` isolation, Single/Multiple/Ranked-Choice (IRV) voting, CSV/PDF reports, activity logs, and online SQLite backups (`PRAGMA integrity_check` + SHA-256).

---

## Quick Start (Standalone `.exe` — Easiest Way)

1. Open `dist\VoteDin\` and double-click **`VoteDin.exe`**.
2. On a brand-new PC without an existing database, `VoteDin.exe` creates `db.sqlite3`, `.env`, and `first_run_admin.txt` (containing your generated `superadmin` password) automatically.
3. To bundle a fresh `.exe` yourself:
   ```powershell
   .\.venv\Scripts\python.exe manage.py collectstatic --noinput
   .\.venv\Scripts\pyinstaller.exe --noconfirm --clean VoteDin.spec
   ```

---

## Developer & LAN Launch Commands (PowerShell)

### Using `uv` (Fastest Setup on Any New PC)
```powershell
# Install uv once (if not installed)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Clone & run immediately (auto-creates .env with a fresh SECRET_KEY & db.sqlite3)
git clone https://github.com/junayedhasan302/VoteDin.git
cd VoteDin
uv sync
uv run python desktop_launcher.py

# Or build VoteDin.exe on the new PC:
uv run python manage.py collectstatic --noinput
uv run pyinstaller --noconfirm --clean VoteDin.spec
```

### Standard `.venv` Commands
```powershell
cd D:\SDP-2\VoteDin

# 1. Browser Mode (http://127.0.0.1:8000)
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000

# 2. Desktop Mode (PyWebView)
.\.venv\Scripts\python.exe desktop_launcher.py

# 3. Central LAN Server (Waitress WSGI on 0.0.0.0:8000)
.\.venv\Scripts\python.exe server_launcher.py

# 4. LAN Desktop Client (on another PC)
.\.venv\Scripts\python.exe client_launcher.py --url http://<SERVER_IP>:8000

# 5. Isolated Clean Testing DB (never touches db.sqlite3)
.\.venv\Scripts\python.exe scripts\init_clean_test_db.py --db db_test_clean.sqlite3
$env:DB_NAME="db_test_clean.sqlite3"; .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000

# 6. Automated Tests & Database Backup / Restore
.\.venv\Scripts\python.exe manage.py test -v 2
.\.venv\Scripts\python.exe manage.py backup_db --type MANUAL
.\.venv\Scripts\python.exe manage.py restore_db <backup_filename.sqlite3>
```

---

## Documentation Index

- [docs/IMPROVEMENT_AUDIT.md](docs/IMPROVEMENT_AUDIT.md) — Complete system audit & resolved findings
- [docs/FINAL_TEST_REPORT.md](docs/FINAL_TEST_REPORT.md) — Automated & smoke test results
- [docs/ADMIN_GUIDE.md](docs/ADMIN_GUIDE.md) — Super Admin, Admin, Manager & Judge workflow
- [docs/USER_GUIDE.md](docs/USER_GUIDE.md) — Voter registration, Tap-to-Login & voting guide
- [docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md) — Presentation & live demo walkthrough
- [docs/BANGLISH_BEGINNER_GUIDE.md](docs/BANGLISH_BEGINNER_GUIDE.md) — Beginner-friendly Banglish architecture guide
- [docs/INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md) — Setup, Windows Firewall & LAN troubleshooting
- [docs/DATABASE.md](docs/DATABASE.md) & [docs/ERD.md](docs/ERD.md) — Schema & Secret Ballot separation
- [docs/SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) & [docs/SRS.md](docs/SRS.md) — Architecture & requirements specification
- [docs/SECURITY_NOTES.md](docs/SECURITY_NOTES.md) — Security controls & honest limitations
- [docs/TEST_REPORT.md](docs/TEST_REPORT.md) — Detailed module test coverage report
- [docs/PROJECT_REPORT_SDP2.md](docs/PROJECT_REPORT_SDP2.md) & [docs/VoteDin_SDP2_Presentation.pptx](docs/VoteDin_SDP2_Presentation.pptx) — Academic report & slides
