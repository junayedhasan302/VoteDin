# Security Architecture, Privacy Guarantees & Limitations — VoteDin

## 1. Implemented Security Controls

1. **Server-Side Role & Scope Authorization:** Every protected route validates authentication, role membership (`SUPER_ADMIN`, `ADMIN`, `MANAGER`, `JUDGE`, `VOTER`), and per-election assignment server-side.
   - `User.save()` strictly synchronizes `is_staff` and `is_superuser` from `role` (demoting an Admin removes staff/superuser flags).
   - `StaffUserRoleForm` prevents privilege escalation to `SUPER_ADMIN`.
2. **Authentication, Rate Limiting & Session Hardening:**
   - Passwords hashed with Django's PBKDF2-SHA256 hasher.
   - Server-side login rate limiting tracks failed attempts per `(username, IP)` (5 attempts / 5 min) plus a higher per-IP ceiling (20 attempts / 5 min) and returns HTTP `429`.
   - `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = 'Lax'`, `CSRF_COOKIE_HTTPONLY = True`, `CSRF_COOKIE_SAMESITE = 'Lax'`.
   - Server-side idle session timeout (`SESSION_IDLE_TIMEOUT_SECONDS = 1800`) expires idle sessions without being reset by `/live/summary/` background polling.
   - Open redirects on login `?next=` and theme/language switches are blocked via `url_has_allowed_host_and_scheme`; theme/language switches require `POST`.
3. **Protected Verification Documents & Upload Validation:**
   - Voter identity verification documents (`verification_docs/`) use randomized UUID filenames and are **blocked from public `/media/` serving**. They are served only via `/admin-panel/voters/<pk>/document/` to Admins/Super Admins or the owning voter.
   - All image and document uploads enforce extension allowlists, 5 MB size caps, and Pillow image verification.
4. **LAN & Host Safety:**
   - `DEBUG=False` in `.env` prevents exposing stack traces to LAN clients.
   - `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` automatically include detected local LAN IPv4 addresses without using wildcard `*`.
   - Served via Waitress WSGI rather than Django's development server for LAN operation.
   - Database backups are stored in `backups/`, strictly outside `static/` and `media/`.
5. **Recent Accounts (Quick Login) Privacy:**
   - Stores **only** `{ identifier, lastUsedAt }` in `localStorage` (`votedin_recent_accounts_v1`, max 6 entries).
   - Never stores plaintext passwords, password hashes, session tokens, or roles; never auto-authenticates; includes per-entry remove and Clear All controls.
   - Users on shared public terminals should click **Clear all** or use a Private/Incognito window.
6. **Google OAuth Status:**
   - Google OAuth is **not implemented** in this codebase (no `allauth`/OAuth packages, routes, or secrets exist). Therefore no Google Cloud Console callback URLs are required. If added in the future, `GOOGLE_OAUTH_CLIENT_ID` and `GOOGLE_OAUTH_CLIENT_SECRET` must live exclusively in `.env`.

---

## 2. Secret Ballot Design: Actual Privacy Guarantees & Honest Limitations

### What VoteDin Guarantees
- **Structural Data Separation:** `BallotParticipation` (recording *who* voted and a confirmation receipt code) and `AnonymousVote` / `AnonymousVoteSelection` (recording *which* candidate(s) were selected) share **no foreign key, no shared receipt code, and no join table**.
- **Coarsened Ballot Timestamps:** `AnonymousVote.cast_bucket` rounds timestamps down to 5-minute intervals.
- **Zero Choice Exposure in Interfaces & Logs:** Neither the Admin Dashboard, Manager Portal, Judge Portal, Django Admin, CSV/PDF exports, `/live/summary/`, nor `AuditLog` expose or log individual candidate selections alongside voter identities.
- **Duplicate Prevention & Reconciliation:** Database-level `UniqueConstraint(election, voter)` inside atomic transactions prevents double-voting and concurrent race conditions. `Publish Results` verifies `BallotParticipation` count == `AnonymousVote` count before publishing.

### Honest Academic Limitations
VoteDin is an **academic SDP 2 demonstration platform** and does **not** claim cryptographic end-to-end verifiability (E2E-V), zero-knowledge proofs, or tamper-proof immunity against a malicious host administrator:
- In SQLite, both `BallotParticipation` and `AnonymousVote` receive monotonically increasing internal `rowid` values in insertion order. Someone with **direct OS/filesystem read access to `db.sqlite3`** could correlate the *k*-th participation with the *k*-th anonymous ballot. Therefore, only the server OS account should have read access to `db.sqlite3` and `backups/`.
- A malicious user with root OS access to the central server PC could also inspect LAN HTTP traffic or directly alter `db.sqlite3` on disk.
- If only one voter casts a ballot during an entire 5-minute bucket or entire election, cardinality/timing correlation could infer that single vote.

---

## 3. Requirements for Real-World Institutional Production Deployment
Before using any voting software for binding real-world institutional elections, the following additional controls are mandatory:
1. **TLS / HTTPS** on all client-server transport (reverse proxy such as Nginx/Caddy with valid certificates).
2. **PostgreSQL** with hardened role permissions, encrypted volumes, and automated off-host encrypted backups.
3. **Independent third-party security audit** and penetration testing.
4. **Formal election governance**, tamper-evident append-only logging (WORM storage), and cryptographic tallying if coercion/admin-insider resistance is required.
