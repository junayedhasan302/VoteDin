# Academic Project Report — SDP 2

**Project Title:** VoteDin — Online Custom Voting System  
**Platform:** Windows Desktop & Local Area Network (LAN) Application  
**Technology Stack:** Python 3.14, Django 6.1, SQLite, Waitress WSGI, PyWebView, Bootstrap 5, Chart.js, ReportLab

---

## Abstract
Traditional paper-based elections in academic institutions suffer from manual voter-roll verification bottlenecks, ballot-counting delays, high administrative overhead, and limited transparency. **VoteDin** is a desktop and LAN-enabled custom voting management system built to solve institutional election challenges for universities, departments, student classes, and clubs. Implemented using Django and wrapped in a native Windows desktop shell via PyWebView, VoteDin combines five-tier role-based access control, a backend-enforced Dynamic Eligibility Engine (supporting AND/OR rules, institutional attributes, and manual whitelists), an atomic Voting Engine (Single Choice, Multiple Choice, and Instant-Runoff Ranked Choice), structural secret ballot separation, bilingual English/Bangla localization, and verifiable online database backups.

---

## Chapter 1: Introduction
### 1.1 Background & Problem Statement
Academic elections frequently require different eligibility policies for every ballot: a university-wide student council poll admits all verified students, a department election restricts voting to one department, and a class representative poll restricts voting to a single department and intake/batch. Manual administration makes enforcing these rules error-prone while preserving voter privacy and preventing duplicate ballots.

### 1.2 Objectives
1. Deliver a genuinely functional desktop + LAN election platform hosted on a central Windows server with Waitress WSGI.
2. Enforce five distinct roles (`Super Admin`, `Admin`, `Manager`, `Judge/Observer`, `Voter`) purely on the backend.
3. Implement a reusable Dynamic Eligibility Engine supporting AND/OR evaluation and clear ineligibility explanations.
4. Implement Single Choice, Multiple Choice, and Instant-Runoff Ranked Choice voting with strict one-vote-per-voter uniqueness and secret ballot separation.
5. Provide interactive results analytics, official CSV/PDF exports, bilingual English/Bangla support, Light/Dark themes, audit logging, and automated database backups.

---

## Chapter 2: System Architecture & Design
### 2.1 Central-Server LAN Model
One Windows computer acts as the central election server, running Django under **Waitress** (`0.0.0.0:8000`) and storing `db.sqlite3` locally. Other computers on the same LAN connect over HTTP via the PyWebView desktop client (`client_launcher.py`) or a web browser, ensuring client computers never directly access or lock the SQLite file.

### 2.2 Modular Django Architecture
VoteDin is structured into ten focused Django applications: `core`, `accounts`, `voters`, `elections`, `candidates`, `eligibility`, `voting`, `results`, `notifications`, and `audit`. Every schema change is versioned via Django migrations, and all queries use Django ORM for clean PostgreSQL portability.

### 2.3 Secret Ballot Separation Design
VoteDin enforces anonymity through architectural separation:
- `BallotParticipation` stores `(election_id, voter_id, voted_at, receipt_code)` with a database `UniqueConstraint(election, voter)`.
- `AnonymousVote` and `AnonymousVoteSelection` store `(uuid, election_id, ballot_hash, cast_bucket)` and `(vote_id, candidate_id, rank)` with zero foreign keys or metadata referencing the voter.
- `cast_bucket` is coarsened to 5-minute intervals to mitigate timing correlation.

---

## Chapter 3: Implementation Highlights
1. **Dynamic Eligibility Engine (`eligibility/services.py`):** Evaluates mandatory security gates (active account, verified identity, verified email) followed by configurable `AND`/`OR` attribute rules (institution, department, intake, student ID/prefixes, membership status, email domain, manual voter list, and custom condition clauses).
2. **Transactional Voting Engine (`voting/services.py`):** Re-verifies election timing, status, and eligibility inside `transaction.atomic()`, inserts `BallotParticipation` first to catch concurrent double-votes at the DB constraint layer, then inserts the anonymous ballot and dispatches a choice-free confirmation notification.
3. **Instant-Runoff Voting Tally (`results/services.py`):** Implements multi-round IRV elimination, ballot redistribution to next ranked active candidates, exhausted-ballot tracking, and tie handling, alongside plurality/multiple-choice tallies and ReportLab PDF generation.
4. **Midnight Election UI System:** Custom CSS theme (`#071426`, `#0B1F3A`, `#164B9B`, `#3B82F6`) with persistent Light/Dark mode, instant English/Bangla language toggle, and 100% locally bundled Bootstrap 5, Bootstrap Icons, and Chart.js assets for offline LAN reliability.

---

## Chapter 4: Testing & Validation
Automated verification was conducted with Django's `TestCase` and `TransactionTestCase` (`python manage.py test -v 2`):
- **14 / 14 automated tests passed** covering registration, login rate limiting, all 5 role boundaries, identity verification workflow, election/candidate guards, AND/OR & manual eligibility, timing restrictions, secret ballot schema separation, 4-thread concurrent duplicate-vote rejection, IRV counting, CSV/PDF export, theme/language persistence, and SQLite backup integrity verification.
- **39 / 39 application endpoints** verified returning HTTP 200 against the seeded dataset.
- **Waitress WSGI + WhiteNoise** verified live with `DEBUG=False`.

---

## Chapter 5: Conclusion & Future Scope
VoteDin meets all functional, architectural, security, and usability goals for SDP 2. For future institutional production deployment beyond academic demonstration, recommended enhancements include PostgreSQL migration, mandatory HTTPS/TLS reverse proxying, cryptographic end-to-end verifiable tallying (such as Helios/ElectionGuard), and multi-factor authentication.
