# Automated & Integration Test Report — VoteDin

**Test Execution Date:** 2026-11-24  
**Environment:** Windows (Python 3.14.10, Django 6.1.3, Waitress 3.0.2, SQLite 3)  
**Test Command:** `.\.venv\Scripts\python.exe manage.py test -v 2`

---

## 1. Automated Django Test Suite Results

**Summary:** **14 / 14 Tests Passed (0 Failures, 0 Errors)** in 24.151 seconds.

| # | Test Case | Module | Status |
|---|---|---|---|
| 1 | `test_voter_registration_and_unverified_initial_status` | Authentication & Registration | **PASS** |
| 2 | `test_login_logout_and_rate_limiting` | Auth, Logout & 429 Brute-Force Rate Limiting | **PASS** |
| 3 | `test_inactive_account_cannot_login_or_vote` | Account Status Enforcement | **PASS** |
| 4 | `test_role_permissions_strict_server_enforcement` | All 5 Roles (Super Admin, Admin, Manager, Judge, Voter) & 403 Guards | **PASS** |
| 5 | `test_account_verification_workflow` | Unverified -> Pending -> Admin Approval -> Eligible | **PASS** |
| 6 | `test_election_and_candidate_crud_and_guards` | Election CRUD, Candidate CRUD, Duplicate Symbol Guard, Post-Start Delete Guard | **PASS** |
| 7 | `test_eligibility_department_intake_and_or_manual` | Dynamic Eligibility (Dept, Intake, AND/OR, Manual List, Custom Clauses) | **PASS** |
| 8 | `test_election_timing_and_paused_restrictions` | Pre-Start, Post-End, and Paused Election Rejection | **PASS** |
| 9 | `test_vote_submission_duplicate_rejection_and_secret_ballot_separation` | Transactional Voting, Duplicate Rejection, Zero Voter-Ballot Schema Link, Sanitized Audit | **PASS** |
| 10 | `test_ranked_choice_irv_calculation_and_exports` | Multi-Round IRV Elimination/Redistribution, CSV Export, PDF Generation | **PASS** |
| 11 | `test_result_visibility_rules` | Unpublished 403 -> Completed+Published 200, Staff-Only Export Guard | **PASS** |
| 12 | `test_theme_and_language_persistence` | Light/Dark Theme & EN/BN Language Persistence | **PASS** |
| 13 | `test_backup_creation_and_validation` | SQLite Online Backup, `PRAGMA integrity_check`, SHA-256 Checksum | **PASS** |
| 14 | `test_concurrent_double_vote_only_one_succeeds` | 4-Thread Concurrent Ballot Submission (`TransactionTestCase`) — Exactly 1 Accepted, 3 Rejected | **PASS** |

---

## 2. Live View & Endpoint Smoke Verification

All **39 core routes** across Admin Portal, Voter Portal, Results, Exports (CSV/PDF/Print), Notifications, Search, Audit Logs, and Settings were verified against the seeded demo dataset (`seed_demo --reset`):
- **Result:** **39 / 39 routes returned HTTP `200 OK`** with zero template errors and zero server exceptions.

---

## 3. Waitress WSGI & Offline Asset Smoke Verification

Tested live with `DEBUG=False` via Waitress (`waitress.create_server` on `127.0.0.1:8091`):
- `GET /health/` -> `200 OK` (`{"status": "ok", "app": "VoteDin", ...}`)
- `GET /accounts/login/` -> `200 OK` (Rendered login screen)
- `GET /static/css/votedin.css` -> `200 OK` (14,830 bytes served via WhiteNoise)
- `GET /static/vendor/bootstrap/bootstrap.min.css` -> `200 OK` (232,803 bytes served via WhiteNoise)

---

## 4. Database Backup Verification

Executed live via `.\.venv\Scripts\python.exe manage.py backup_db --type MANUAL`:
- Output file: `backups/votedin_backup_20261124_001753_manual.sqlite3`
- Size: 622,592 bytes
- SQLite `PRAGMA integrity_check`: `valid=True` (`ok`)
- SHA-256 recorded in `BackupRecord` and logged in `AuditLog`.
