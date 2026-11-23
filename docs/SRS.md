# Software Requirements Specification (SRS) — VoteDin

**Project Name:** VoteDin — Online Custom Voting System  
**Project Type:** Software Development Project 2 (SDP 2)  
**Platform:** Windows Desktop Application (PyWebView) + Local Area Network (LAN) Central Server (Django + Waitress + SQLite)

---

## 1. Introduction

### 1.1 Purpose
VoteDin is a role-based desktop and LAN voting management platform built for universities, academic departments, student classes, clubs, and institutional committees. It enables election administrators to define elections, manage candidates, verify voter identities, enforce dynamic eligibility rules, conduct secret-ballot voting, and generate transparent aggregated results and official reports.

### 1.2 Scope
The system operates on a client-server LAN model:
- One **Central Server PC** runs Django via the Windows-compatible **Waitress** WSGI server and hosts the **SQLite** database locally.
- **Client PCs** connect over the LAN using either the native **PyWebView Desktop Client** (`client_launcher.py`) or a standard web browser pointing to `http://<SERVER_IP>:8000`.
- Client PCs never directly access or modify the SQLite database file.

---

## 2. User Roles & Functional Requirements

| Role | Core Capabilities | Explicit Restrictions |
|---|---|---|
| **Super Admin** | Full system access, manage admins/users/roles, system settings, audit logs, database backups, system statistics | Single primary super admin governance |
| **Admin** | Election CRUD, candidate CRUD, voter registration & identity verification, eligibility rule configuration, assign managers & judges, publish results, reports | Cannot modify system-wide settings, audit logs, or backups |
| **Manager** | Manage assigned elections only, manage candidates & eligibility for assigned elections, view authorized statistics | Cannot access unassigned elections or global voter/system settings |
| **Judge / Observer** | Read-only monitoring of assigned elections, view authorized reports & results | Cannot cast votes, edit ballots, or modify election/candidate records |
| **Voter** | Self-register, manage profile, submit verification documents, discover eligible elections, cast final anonymous ballots, view participation receipts & published results | Cannot vote in ineligible/closed/paused elections, cannot vote twice, cannot access staff portal |

---

## 3. Core Functional Modules

### 3.1 Authentication & Identity Verification
- Secure Django authentication with PBKDF2 password hashing, CSRF protection, session expiry, password change, and password reset workflow.
- Server-side login rate limiting (`LOGIN_RATE_LIMIT_MAX_ATTEMPTS` within `LOGIN_RATE_LIMIT_WINDOW_SECONDS`).
- Both Admin-provisioned and Voter self-registered accounts.
- Four-stage identity verification lifecycle: `UNVERIFIED -> PENDING -> VERIFIED / REJECTED`.

### 3.2 Election & Candidate Management
- Supports six election types: University, Department, Class Representative, General, Club/Organization, and Custom.
- Supports seven statuses: Draft, Published, Upcoming, Active, Paused, Completed, Cancelled.
- Enforces schedule boundaries (`start_time` / `end_time`), locks ballot-structure fields once ballots exist, prevents deletion of candidates after voting starts, and requires an audited administrative justification to reopen a completed election.

### 3.3 Dynamic Eligibility Engine
- Backend-only rule evaluation (`EligibilityService.evaluate`) with configurable **AND / OR** logic.
- Supported criteria: Institution, Department, Intake/Batch, Student ID (exact & prefix wildcards), Membership Status, Institutional Email Domain, Verified Identity, Account Status, Email Verification, Manual Voter List, and Custom Condition Clauses.
- Provides clear explanations of why a voter is ineligible and re-evaluates immediately prior to ballot recording.

### 3.4 Voting Engine & Secret Ballot Separation
- Supports **Single Choice**, **Multiple Choice** (with configurable maximum), and **Ranked Choice** (Instant-Runoff Voting).
- Enforces one ballot per voter per election using database-level `UniqueConstraint(election, voter)` inside atomic database transactions.
- Maintains structural separation between `BallotParticipation` (identity + receipt) and `AnonymousVote` / `AnonymousVoteSelection` (candidate choices with zero voter foreign key and 5-minute coarsened timestamps).

### 3.5 Results, Analytics & Reporting
- Real-time database-backed KPIs, Chart.js visualizations, turnout calculations, winner/tie detection, and full multi-round **Instant-Runoff Voting (IRV)** tallying.
- Respects three result visibility policies: Hidden Until Completion, Live Aggregated, and Published After Completion.
- Supports CSV export, branded ReportLab PDF reports, and printable HTML reports without ever exposing voter-to-ballot associations.

---

## 4. Non-Functional Requirements

- **Usability & Localization:** Bilingual **English** and **Bangla** UI switching; persistent **Light** and **Dark** (*Midnight Election*) themes; 100% offline local static assets (Bootstrap 5, Bootstrap Icons, Chart.js).
- **Security:** Server-side authorization on every endpoint, ORM queries preventing SQL injection, file upload validation (size, extension, Pillow verification), sanitized audit logging, and `DEBUG=False` in LAN mode.
- **Maintainability & Portability:** Modular 10-app Django architecture; SQLite for academic demonstration with clean environment-driven PostgreSQL readiness (`DB_ENGINE=postgresql`).
