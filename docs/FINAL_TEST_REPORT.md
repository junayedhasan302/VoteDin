# Final Test Report — VoteDin

**Report Date:** 2026-11-24  
**Environment:** Windows (Python 3.14.10, Django 6.1.3, Waitress 3.0.2, PyWebView 6.2.1, SQLite 3)

---

## 1. Automated Django Test Suite (`manage.py test -v 2`)

**Result:** **24 / 24 Tests PASSED** (0 Failures, 0 Errors) in **33.549 seconds**.

| Suite | Test Case | Status |
|---|---|---|
| `core.tests` | `test_voter_registration_and_unverified_initial_status` | **PASS** |
| `core.tests` | `test_login_logout_and_rate_limiting` | **PASS** |
| `core.tests` | `test_inactive_account_cannot_login_or_vote` | **PASS** |
| `core.tests` | `test_role_permissions_strict_server_enforcement` | **PASS** |
| `core.tests` | `test_account_verification_workflow` | **PASS** |
| `core.tests` | `test_election_and_candidate_crud_and_guards` | **PASS** |
| `core.tests` | `test_eligibility_department_intake_and_or_manual` | **PASS** |
| `core.tests` | `test_election_timing_and_paused_restrictions` | **PASS** |
| `core.tests` | `test_vote_submission_duplicate_rejection_and_secret_ballot_separation` | **PASS** |
| `core.tests` | `test_ranked_choice_irv_calculation_and_exports` | **PASS** |
| `core.tests` | `test_result_visibility_rules` | **PASS** |
| `core.tests` | `test_theme_and_language_persistence` | **PASS** |
| `core.tests` | `test_backup_creation_and_validation` | **PASS** |
| `core.tests` | `test_concurrent_double_vote_only_one_succeeds` (4-thread `TransactionTestCase`) | **PASS** |
| `core.tests_expanded` | `test_all_roles_login_invalid_credentials_and_open_redirect_blocked` | **PASS** |
| `core.tests_expanded` | `test_recent_accounts_ui_present_and_no_password_storage` | **PASS** |
| `core.tests_expanded` | `test_session_idle_timeout_and_polling_does_not_extend_idle` | **PASS** |
| `core.tests_expanded` | `test_role_demotion_revokes_staff_and_blocks_superadmin_escalation` | **PASS** |
| `core.tests_expanded` | `test_duplicate_registration_and_rejection_workflow` | **PASS** |
| `core.tests_expanded` | `test_protected_verification_document_access` | **PASS** |
| `core.tests_expanded` | `test_complete_end_to_end_election_lifecycle` | **PASS** |
| `core.tests_expanded` | `test_live_summary_and_database_management_access` | **PASS** |
| `core.tests_expanded` | `test_isolated_backup_and_restore_roundtrip` | **PASS** |
| `core.tests_expanded` | `test_tap_to_login_env_gate_and_roles` | **PASS** |

---

## 2. Live HTTP & Launcher Smoke Tests (Executed)

1. **Django Check & Route Verification:**
   - `manage.py check`: **0 issues**
   - Admin & Voter HTTP routes verified against existing `db.sqlite3` (23 users, 4 elections, 18 ballots intact):
     - Admin routes (`/admin-panel/`, `/admin-panel/elections/`, `/admin-panel/elections/create/`, `/admin-panel/elections/<pk>/`, `/admin-panel/voters/`, `/admin-panel/candidates/`, `/admin-panel/audit/database/`, `/accounts/users/`, `/live/summary/`): **9 / 9 HTTP `200 OK`**
     - Voter routes (`/voter/`, `/voter/participation/`, `/voter/profile/`, `/results/voter/`, `/live/summary/`): **5 / 5 HTTP `200 OK`**
2. **Waitress WSGI, Desktop Reuse & LAN Client Health Check (Port 8092):**
   - `desktop_launcher._is_votedin_running('http://127.0.0.1:8092')`: **`True`**
   - `client_launcher.check_server_health('http://127.0.0.1:8092')`: **`True` (`Connected to VoteDin server`)**
   - `GET /static/js/votedin.js`: **`200 OK`** (contains `votedin_recent_accounts_v1`)
3. **Isolated Clean Testing Database Script (`scripts/init_clean_test_db.py`):**
   - Verified creating `db_test_clean.sqlite3` with 1 Super Admin (`users=1`, `elections=0`) without touching `db.sqlite3`.
4. **Backup Verification (`manage.py backup_db --type MANUAL`):**
   - Created `backups/votedin_backup_20261124_021140_manual.sqlite3` (634,880 bytes, `valid=True`, `PRAGMA integrity_check = ok`) and `backups/votedin_backup_20261205_004645_manual.sqlite3` (647,168 bytes, `valid=True`).
5. **Standalone Windows Executable (`dist\VoteDin\VoteDin.exe`):**
   - Built via `pyinstaller --noconfirm --clean VoteDin.spec`.
   - Verified `VoteDin.exe --headless-check --port 8095` exited with code `0`, automatically initializing `.env`, `db.sqlite3` (606,208 bytes), and `first_run_admin.txt` cleanly.

---

## 3. Manual Interactive Tests Not Yet Performed by Agent

The following interactive GUI/network tests require an interactive Windows desktop / second LAN PC and were **not** executed in the headless agent shell:
- Interactive visual inspection of the native **PyWebView** window (`start_desktop.bat`) and persistent `.webview_profile` `localStorage` across window restarts.
- Interactive **Chrome/Edge** browser clicking of Recent Accounts, modal confirmations, and Chart.js rendering.
- Physical **two-computer LAN test** across a live Wi-Fi/Ethernet router using `start_server.bat` and `start_client.bat http://<SERVER_IP>:8000`.
