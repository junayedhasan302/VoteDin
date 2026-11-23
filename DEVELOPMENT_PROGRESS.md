# VoteDin — Development Progress Log

Project Directory: `D:\SDP-2\VoteDin`  
Environment: Windows, Python 3.14.10, Django 6.1.3, Waitress 3.0.2, PyWebView 6.2.1, SQLite 3

---

## PHASE 01 — Environment & Foundation [COMPLETED]
- Inspected workspace (`D:\SDP-2\VoteDin`), verified Python 3.14.10 and Git 2.51.0.
- Created `.venv` virtual environment and verified Python 3.14 compatibility across all dependencies (`django==6.1.3`, `waitress==3.0.2`, `pywebview==6.2.1`, `pythonnet==3.2.1`, `pillow==13.0.0`, `reportlab==5.1.0`, `whitenoise==6.12.0`, `python-dotenv==1.2.4`, `python-pptx==1.0.2`).
- Created `.gitignore`, `.env.example`, `.env` (with cryptographically generated `SECRET_KEY`), and `requirements.txt`.
- Bundled local offline vendor assets (`Bootstrap 5.3.3`, `Bootstrap Icons 1.11.3`, `Chart.js 4.4.7`) into `static/vendor/`.
- Configured `votedin_project/settings.py` (SQLite default + PostgreSQL env switchability, WhiteNoise, `DEBUG=False`, media/backup isolation).

## PHASE 02 — Database & Authentication [COMPLETED]
- Implemented custom `User` model (`accounts.User`) with 5 roles (`SUPER_ADMIN`, `ADMIN`, `MANAGER`, `JUDGE`, `VOTER`) before initial migrations.
- Implemented all relational models across `accounts`, `voters`, `elections`, `candidates`, `eligibility`, `voting`, `notifications`, and `audit` with composite indexes and unique constraints.
- Created and applied all initial migrations cleanly (`makemigrations` + `migrate`).
- Implemented authentication views (login with DB-backed 429 rate limiting, voter self-registration, logout, password change, password reset workflow, Super Admin user/role management).

## PHASE 03 — Admin Dashboard [COMPLETED]
- Built Midnight Election desktop sidebar layout (`admin_base.html`) with role-scoped navigation, global search, bilingual EN/BN toggle, Light/Dark theme persistence, and notifications badge.
- Implemented real DB-backed Overview Dashboard (KPIs, Chart.js turnout bar chart, pending verifications, recent elections).
- Implemented full Election CRUD, lifecycle controls (publish, pause, resume, complete, cancel, authorized reopen with required audit reason, publish results), Candidate CRUD with post-start delete protection, Voter management, Identity Verification review, Institution/Department management, and Manager/Judge assignments.

## PHASE 04 — Eligibility Engine [COMPLETED]
- Implemented reusable backend `EligibilityService` supporting mandatory security gates + configurable `AND`/`OR` logic across Institution, Department, Intake/Batch, Student ID (exact & wildcard prefix), Membership Status, Email Domain, Manual Voter List, and Custom Condition Clauses.
- Built Admin Eligibility Editor with live voter-by-voter evaluation preview and explanation strings.

## PHASE 05 — Voter Dashboard [COMPLETED]
- Built dedicated Voter Portal (`voter_base.html`) with Dashboard, Available Elections (with live eligibility badges & reasons), Upcoming Elections, Candidate Details, My Participation History, Published Results, Profile & Verification Document submission, and Notifications.

## PHASE 06 — Voting Engine [COMPLETED]
- Implemented atomic transactional `VotingService` with strict Secret Ballot separation (`BallotParticipation` vs. `AnonymousVote` + `AnonymousVoteSelection` with zero voter FK and 5-minute coarsened `cast_bucket`).
- Implemented Single Choice, Multiple Choice (max choices enforced), and Ranked Choice (IRV) voting booth with Review & Confirmation modal and double-submit protection.
- Enforced one-vote-per-voter uniqueness at the database constraint level.

## PHASE 07 — Results & Analytics [COMPLETED]
- Implemented `ResultService` supporting Plurality, Multiple-Choice, and full multi-round **Instant-Runoff Voting (IRV)** counting with tie detection and exhausted ballot tracking.
- Built interactive Chart.js bar & doughnut charts, IRV round-by-round breakdown, CSV export, branded ReportLab PDF reports, and Printable HTML report views respecting result visibility policies.

## PHASE 08 — Desktop & Network Integration [COMPLETED]
- Created `server_launcher.py` & `start_server.bat` (Waitress WSGI central LAN server with automatic startup backup and LAN IPv4 detection).
- Created `desktop_launcher.py` & `start_desktop.bat` (PyWebView local desktop app with embedded Waitress server).
- Created `client_launcher.py` & `start_client.bat` (PyWebView LAN client connecting over HTTP with zero direct DB access and offline troubleshooting screen).
- Created `scripts/configure_firewall.ps1` for Windows Defender Firewall Private-profile TCP 8000 rule.

## PHASE 09 — Testing, Demo Data, Backups & Documentation [COMPLETED]
- Executed `manage.py test -v 2`: **14 / 14 automated tests PASSED** (0 failures, 0 errors), including 4-thread concurrent duplicate-vote rejection (`TransactionTestCase`), IRV counting, role boundaries, secret ballot separation, and backup validation.
- Verified **39 / 39 application endpoints** returning HTTP `200 OK` against the seeded dataset.
- Verified live **Waitress WSGI** server + WhiteNoise offline static assets with `DEBUG=False`.
- Created repeatable `seed_demo` management command generating 20 demo accounts (all 5 roles), 5 elections (Scenarios A, B, C, Upcoming Manual, Completed Published), and local gitignored `demo_credentials.txt`.
- Verified live `manage.py backup_db --type MANUAL` producing a `PRAGMA integrity_check = ok` backup with SHA-256 checksum.
- Authored all 10 required docs in `docs/`, plus `README.md`, `docs/PROJECT_REPORT_SDP2.md`, `docs/PRESENTATION_SLIDES.md`, and `docs/VoteDin_SDP2_Presentation.pptx`.
