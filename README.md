# VoteDin — Online Custom Voting System

**VoteDin** is a complete, database-driven, role-based Windows desktop and LAN voting management platform built for the **SDP 2 Academic Project**.

Designed around the **Midnight Election** aesthetic, VoteDin enables universities, academic departments, classes, and student organizations to create custom elections, verify voter identities, enforce dynamic backend eligibility rules, conduct secret-ballot voting (Single Choice, Multiple Choice, and Instant-Runoff Ranked Choice), and produce verifiable analytics and official reports.

---

## Key Features

- **Desktop + Central LAN Architecture:** Runs natively on Windows via **PyWebView** and serves LAN clients via **Waitress WSGI**. Client computers connect over HTTP and never touch `db.sqlite3`.
- **Five Server-Enforced Roles:** `Super Admin`, `Admin`, `Manager` (scoped to assigned elections), `Judge / Observer` (read-only), and `Voter`.
- **Voter Identity Verification Workflow:** Supports both admin-provisioned accounts and voter self-registration (`Unverified -> Pending -> Verified / Rejected`) with document upload validation.
- **Dynamic Eligibility Engine:** Backend-only evaluation with configurable **AND / OR** logic across Institution, Department, Intake/Batch, Student ID (exact & prefix wildcards), Membership Status, Institutional Email Domain, Manual Voter List, and Custom Condition Clauses — with human-readable ineligibility explanations.
- **Secure Secret Ballot Voting:** Atomic transactional voting with DB-enforced one-vote-per-election uniqueness, concurrent duplicate prevention, and structural separation between `BallotParticipation` and `AnonymousVote` / `AnonymousVoteSelection`.
- **Three Voting Methods:** Single Choice, Multiple Choice (configurable max), and Ranked Choice with full round-by-round **Instant-Runoff Voting (IRV)** tallying.
- **Analytics, Charts & Reports:** Real-time DB metrics, Chart.js graphs, CSV export, branded ReportLab PDF reports, and printable reports.
- **Bilingual & Dual-Theme UI:** Instant **English / বাংলা** switching, persistent **Dark / Light** themes, and 100% locally bundled Bootstrap 5, Icons, and Chart.js assets for offline LAN reliability.
- **Audit Logging & Validated Backups:** Sanitized audit logs (never logging passwords, tokens, or ballot choices) and online SQLite backups (`sqlite3.backup()`, `PRAGMA integrity_check`, SHA-256) stored outside `static/` and `media/`.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.14.10 |
| Backend Framework | Django 6.1.3 |
| Production LAN WSGI Server | Waitress 3.0.2 + WhiteNoise 6.12.0 |
| Desktop Wrapper | PyWebView 6.2.1 (WebView2) |
| Database | SQLite 3 (PostgreSQL-ready via `.env`) |
| Frontend | Django Templates, Bootstrap 5.3.3 (local), Bootstrap Icons, Chart.js 4.4.7, Custom CSS |
| PDF & Slide Generation | ReportLab 5.1.0, Pillow 13.0.0, python-pptx 1.0.2 |

---

## Quick Start & Installation

```powershell
cd D:\SDP-2\VoteDin
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and set a secure random SECRET_KEY
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
.\.venv\Scripts\python.exe manage.py seed_demo --reset
```

---

## Launching VoteDin

### 1. Browser Mode (Local Web)
```powershell
.\start_browser.bat
# or:
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### 2. Local Desktop Application (PyWebView)
```powershell
.\start_desktop.bat
# or:
.\.venv\Scripts\python.exe desktop_launcher.py
```
*(Automatically reuses an already-running VoteDin server on port 8000 if healthy.)*

### 3. Central LAN Server (Server PC — Waitress WSGI)
```powershell
.\start_server.bat
# or:
.\.venv\Scripts\python.exe server_launcher.py
```
To allow LAN clients on your Private Wi-Fi/Ethernet network, run once as Administrator:
```powershell
.\scripts\configure_firewall.ps1 -Port 8000
```

### 4. Desktop LAN Client (Other Computers on Same LAN)
```powershell
.\start_client.bat http://<SERVER_IP>:8000
# or:
.\.venv\Scripts\python.exe client_launcher.py --url http://<SERVER_IP>:8000
```
Clients can also open `http://<SERVER_IP>:8000` in any modern browser on the LAN.

### 5. Isolated Clean Testing Database (Safe Testing)
```powershell
.\.venv\Scripts\python.exe scripts\init_clean_test_db.py --db db_test_clean.sqlite3
$env:DB_NAME="db_test_clean.sqlite3"
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

---

## Demo Accounts

Running `python manage.py seed_demo --reset` generates fresh, secure temporary credentials and saves them to the gitignored local file `demo_credentials.txt` (and `demo_credentials.json`). No hardcoded credentials are committed to source control.

Key demo accounts include:
- `superadmin` (Super Admin)
- `admin_rafiq`, `admin_nusrat` (Admins)
- `manager_tanvir`, `manager_farhana` (Election Managers)
- `judge_kamrul`, `judge_sabina` (Judges / Observers)
- `voter_cse52_1` .. `voter_cse52_4` (Verified CSE Intake 52 — eligible for Scenarios A, B, C)
- `voter_cse51_1` (Verified CSE Intake 51 — eligible for A & B, ineligible for C)
- `voter_eee52_1` (Verified EEE Intake 52 — eligible for A, ineligible for B & C)
- `voter_pending` / `voter_unverified` (Identity verification workflow demo)
- `voter_inactive` (Deactivated account restriction demo)

---

## Running Tests & Backups

```powershell
# Run full automated test suite (14 tests including concurrency & IRV)
.\.venv\Scripts\python.exe manage.py test -v 2

# Create a validated manual database backup
.\.venv\Scripts\python.exe manage.py backup_db --type MANUAL
```

---

## Documentation

Complete documentation is located in [`docs/`](docs/):
- [SRS.md](docs/SRS.md) — Software Requirements Specification
- [DATABASE.md](docs/DATABASE.md) — Database Schema & Relationships
- [ERD.md](docs/ERD.md) — Entity-Relationship Diagram
- [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) — Desktop & LAN Architecture
- [INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md) — Installation, Firewall & LAN Troubleshooting
- [USER_GUIDE.md](docs/USER_GUIDE.md) — Voter User Guide
- [ADMIN_GUIDE.md](docs/ADMIN_GUIDE.md) — Administrator, Manager & Judge Guide
- [TEST_REPORT.md](docs/TEST_REPORT.md) — Executed Test Results
- [SECURITY_NOTES.md](docs/SECURITY_NOTES.md) — Secret Ballot Guarantees & Production Hardening
- [DEMO_GUIDE.md](docs/DEMO_GUIDE.md) — Live Demonstration Walkthrough
- [PROJECT_REPORT_SDP2.md](docs/PROJECT_REPORT_SDP2.md) — Academic SDP 2 Project Report
- [PRESENTATION_SLIDES.md](docs/PRESENTATION_SLIDES.md) & `docs/VoteDin_SDP2_Presentation.pptx` — Presentation Deck
