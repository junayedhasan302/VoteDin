# VoteDin — Improvement Audit

**Audit date:** 2026-11-24
**Scope:** Entire existing project at `D:\SDP-2\VoteDin` (10 Django apps, templates, launchers, tests, docs).
**Method:** Source code review of every app plus inspection of the live database contents and the existing test run.

## 0. Starting State (verified before any change)

| Item | Finding |
|---|---|
| Code safety net | Git baseline commit `16844c9` created (code only; `.env`, `db.sqlite3`, credentials are gitignored and were **not** committed). |
| Database safety net | Verified backup `backups/votedin_backup_20261124_021140_manual.sqlite3` (`PRAGMA integrity_check = ok`, SHA-256 recorded). |
| Live data preserved | 23 users (1 Super Admin, 2 Admins, 2 Managers, 2 Judges, 16 Voters incl. user-created accounts), 4 elections, 18 ballots / 18 participations. **Nothing was reset.** |
| Migrations | All applied; no unapplied migrations. |
| Existing tests | 14 / 14 passing (`manage.py test`). PowerShell reports exit code 1 only because Django logs expected 403 warnings to stderr. |
| Google OAuth | **Not implemented anywhere in the code.** No `allauth`/OAuth package, no OAuth routes, no OAuth env vars. There are therefore **no callback URLs to register** in Google Cloud Console. (See §6.) |

## 1. Findings

Severity: **High** = security/privacy or correctness risk · **Medium** = workflow gap or confusing behaviour · **Low** = polish.

### 1.1 Security & Privacy

| # | Sev | Finding | Recommended solution | Affected files |
|---|---|---|---|---|
| S1 | **High** | Voter **identity documents** (`media/verification_docs/…`) are served by the public `/media/` route **without any authentication**, using the original (guessable) filename. | Serve verification documents only through an authenticated view (Admin or document owner); randomise stored filenames. | `votedin_project/urls.py`, `voters/models.py`, `voters/views.py` |
| S2 | **High** | **Open redirect**: `login_view` accepts `?next=//evil.example`, and the theme/language switches redirect to any `next`/`Referer`. | Validate with `url_has_allowed_host_and_scheme`. Make theme/language switches POST-only. | `accounts/views.py`, `core/views.py` |
| S3 | **High** | `User.save()` never removes `is_staff`: an Admin demoted to Voter keeps Django-admin login rights. The edit form also allows promoting anyone to `SUPER_ADMIN`. | Derive `is_staff`/`is_superuser` strictly from role. Exclude `SUPER_ADMIN` from the role choices in management forms. | `accounts/models.py`, `accounts/forms.py` |
| S4 | **High** | **Results visibility:** voters could see final tallies of `HIDDEN_UNTIL_END` elections the moment voting ended, **without an administrator publishing them**. Admins could also publish results while voting was still open. | Voters see results only after an Admin publishes, except elections explicitly configured for live results. Publishing requires a closed election, a preview, and reconciliation. | `elections/models.py`, `elections/views.py` |
| S5 | Medium | `ALLOWED_HOSTS` in `.env` contains `*` (accepts any Host header). | Auto-allow this machine's own LAN IPv4 addresses at startup, then remove `*`. | `votedin_project/settings.py`, `.env` |
| S6 | Medium | Login rate limit counts failures per **username OR IP**, so 5 typos on *any* account lock the whole PC (e.g. the desktop app on `127.0.0.1`) for 5 minutes, which blocks multi-account testing. | Lock per (username + IP); separate, higher per-IP ceiling. | `accounts/views.py` |
| S7 | Medium | `SESSION_SAVE_EVERY_REQUEST=True` creates a sliding expiry. Any background polling would keep idle sessions alive forever. | Server-side idle timeout that ignores background polling requests, plus an absolute session lifetime. | `votedin_project/settings.py`, `core/middleware.py` |
| S8 | Medium | Managers could switch an assigned election to *live results*, revealing tallies to voters. | Only Admins may change result visibility. | `elections/forms.py` |
| S9 | Medium | **Secret-ballot limitation (honest finding):** SQLite gives both `BallotParticipation` and `AnonymousVote`/`AnonymousVoteSelection` an insertion-ordered internal rowid. Someone with **direct read access to `db.sqlite3`** could correlate the *k*-th participation with the *k*-th anonymous ballot. No application screen, export, API or log exposes this, but the previous documentation understated the risk. | Not fixable without a redesign (e.g. batched, shuffled ballot insertion). Documented honestly in `SECURITY_NOTES.md`. Only the server OS account should be able to read the DB file. | `docs/SECURITY_NOTES.md` |
| S10 | Low | `CSRF_COOKIE_HTTPONLY=False` although no JavaScript reads the token. | Set to `True`. | `settings.py` |

### 1.2 Election Workflow

| # | Sev | Finding | Recommended solution | Files |
|---|---|---|---|---|
| W1 | **High** | The election form exposes all 7 raw statuses (`Draft/Published/Upcoming/Active/Paused/Completed/Cancelled`). An election can be created directly as *Active* with no candidates or voters. | Remove status from the form. New elections are always **Draft**; status changes only through guided actions (Open / Pause / Resume / Close / Cancel). | `elections/forms.py`, `elections/views.py` |
| W2 | **High** | "Publish election" checks only that a candidate exists: no eligible-voter check, no schedule check, no confirmation screen. | Pre-flight **Open Election** page: ≥1 approved candidate, ≥1 eligible voter, valid schedule, allowed state; optional "start now"; explicit confirmation. | `elections/views.py`, new template |
| W3 | **High** | No result preview/reconciliation before publishing. Reopening a completed election left results published. Unpublishing had no reason/audit. | **Publish Results** preview page (totals, candidate tallies, participations vs. ballots reconciliation). Reopen auto-unpublishes. Corrections require a written reason and are audited. | `elections/views.py`, new template |
| W4 | Medium | Candidates could be edited (renamed) after voting started; only deletion was blocked. | Lock add/edit/delete once voting has started or ballots exist. | `candidates/views.py` |
| W5 | Medium | Eligibility is configured on a separate, advanced page; a new election silently defaults to "all verified voters". | "Who can vote?" presets in the create form (all approved voters / institution / department / intake / manual list). The advanced editor stays available. | `elections/forms.py`, `elections/views.py` |
| W6 | Medium | A self-registered voter who already entered a Student ID must still find the Profile page and press "Submit for verification". | Registration with a Student ID goes straight to *Pending Approval*. | `accounts/views.py` |
| W7 | Medium | Voter status wording is technical (`UNVERIFIED/PENDING/VERIFIED/REJECTED`, plus account active flag and membership `SUSPENDED`). | One plain status: **Registered · Pending Approval · Approved · Rejected · Suspended**, with quick Approve/Reject in the voter list. | `voters/models.py`, templates |
| W8 | Low | Candidate "symbol" is mandatory and unexplained. | Optional; auto-generated (`C-01`, …) when blank. | `candidates/forms.py` |
| W9 | Low | No voter CSV import exists. | Out of scope (spec: "if an existing import feature supports it"). Voters can be created individually or self-register. | — |

### 1.3 Navigation & UX

| # | Sev | Finding | Recommended solution |
|---|---|---|---|
| U1 | Medium | Admin sidebar has 12 entries with internal terms (Eligibility, Managers, Judges, Audit Logs, Notifications). | Re-organise into the 10 requested sections: Dashboard, Elections, Voters, Candidates, Results, User Management (users + manager/judge assignments), Reports, Activity Logs, Database & Backup, Settings. Eligibility moves inside each election. |
| U2 | Medium | Dashboard lacks draft/completed counts, total candidates and recent activity. Some empty states have no call to action. | Add the requested KPIs, a recent-activity feed and empty states with a primary button. |
| U3 | Medium | Voter portal has 6 menu items and lists elections the voter cannot vote in. | Voter menu: **Home · My Votes · Results · Profile**. Home shows elections the voter can take part in (open / coming soon / voted), with other elections collapsed. |
| U4 | Medium | Vote booth has no plain-language instructions. | Numbered "How to vote" box adapted to each voting method. |
| U5 | Low | Election detail page has no guidance on what to do next. | **Setup checklist** (Details → Candidates → Who can vote → Open → Close → Publish). |
| U6 | Low | No indicator of which database is active (production vs. testing). | Show the active database label in the staff sidebar; full path on Database & Backup. |

### 1.4 Platform, Database & Launchers

| # | Sev | Finding | Recommended solution |
|---|---|---|---|
| P1 | Medium | Static files are served from `staticfiles/` only. CSS/JS edits are invisible until `collectstatic` runs, which makes the browser and desktop look out of date. | `WHITENOISE_USE_FINDERS=True`. |
| P2 | Medium | `desktop_launcher.py` starts a **second** server on another port when 8000 is busy, instead of reusing the running VoteDin server. | Reuse an already-running VoteDin server; only start one if none responds. |
| P3 | Medium | PyWebView runs in private mode by default, so browser storage (needed for Recent Accounts) is wiped on every launch. | Persistent storage directory for the desktop window. |
| P4 | Medium | No browser launcher, no safe separate testing database, no restore tool, no database status page. | `start_browser.bat`, `scripts/init_clean_test_db.py` (refuses to touch the production DB), `restore_db` command with automatic pre-restore backup, **Database & Backup** page (location, size, integrity, row counts, reconciliation, backup history). |
| P5 | Low | No live updates; dashboards go stale. | Lightweight polling (30 s, paused when the tab is hidden, back-off on errors). Aggregate counts only; no tallies to voters. |

### 1.5 Test Coverage Gaps

Missing: invalid username vs. invalid password, session idle expiry, suspended accounts, duplicate registration, rejection workflow, open-election pre-flight failures (no candidates / no eligible voters / invalid dates), close/cancel, unauthorized publication, publication before close, open redirects, protected document access, the complete end-to-end lifecycle, restore in an isolated directory, Recent Accounts behaviour (no password stored), live endpoint privacy, and data persistence across a fresh DB connection.

## 2. Implementation Plan

| Phase | Work | DB / migration impact |
|---|---|---|
| B | Verified backup and git baseline (done); clean test DB script | None |
| D | Navigation, dashboard, voter portal, consistent components | None |
| E | Guided lifecycle (Open / Close / Publish preview / corrections), presets, candidate lock, voter statuses | None (form-level choices only) |
| F | Recent Accounts (username-only `localStorage`), session hardening | None |
| G | Browser launcher, desktop server reuse, persistent WebView storage, LAN host auto-detection | None |
| H | Database & Backup page, restore command, live polling | None |
| I | Security fixes S1–S8, S10 | **One state-only migration**: `voters.0002` changes the `upload_to` of `verification_document` to a randomising function. No column or data changes; existing files keep their paths. |
| J/K | Tests, docs | None |

## 3. Status

All items above except **S9** (documented limitation) and **W9** (out of scope) were implemented in this pass. See `docs/FINAL_TEST_REPORT.md` for verification.
