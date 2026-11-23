# Security Architecture, Privacy Guarantees & Limitations — VoteDin

## 1. Implemented Security Controls

1. **Server-Side Role & Scope Authorization:** Every protected route validates authentication, role membership (`SUPER_ADMIN`, `ADMIN`, `MANAGER`, `JUDGE`, `VOTER`), and per-election assignment server-side. Frontend visibility is never relied upon for security.
2. **Authentication & Brute-Force Protection:**
   - Passwords hashed with Django's PBKDF2-SHA256 hasher.
   - Server-side login rate limiting tracks failed attempts per username/IP in `LoginAttempt` and returns HTTP `429 Too Many Requests` when thresholds are exceeded.
   - HTTP-only session cookies and configurable session timeout (`SESSION_COOKIE_AGE`).
3. **CSRF & Input Validation:**
   - Django CSRF middleware enabled on all state-changing `POST` forms with configurable `CSRF_TRUSTED_ORIGINS` for LAN IP access.
   - All database queries use Django ORM (parameterized queries preventing SQL injection).
   - Uploaded profile photos, candidate photos, and verification documents validate extension allowlists, 5 MB file-size limit, and Pillow image verification.
4. **LAN Deployment Safety:**
   - `DEBUG=False` in `.env` prevents exposing Django stack traces or settings to LAN clients.
   - Served via Waitress WSGI rather than Django's development server.
   - Database backups are stored in `backups/`, strictly outside public `static/` and `media/`.

---

## 2. Secret Ballot Design: Actual Privacy Guarantees & Honest Limitations

### What VoteDin Guarantees
- **Structural Data Separation:** `BallotParticipation` (recording *who* voted and a confirmation receipt code) and `AnonymousVote` / `AnonymousVoteSelection` (recording *which* candidate(s) were selected) share **no foreign key, no shared receipt code, and no join table**.
- **Coarsened Ballot Timestamps:** `AnonymousVote.cast_bucket` rounds timestamps down to 5-minute intervals so ballots cannot be trivially matched to `BallotParticipation.voted_at` by exact second/microsecond.
- **Zero Choice Exposure in Interfaces & Logs:** Neither the Admin Dashboard, Manager Portal, Judge Portal, Django Admin, CSV/PDF exports, nor `AuditLog` expose or log individual candidate selections alongside voter identities.
- **Duplicate Prevention:** Database-level `UniqueConstraint(election, voter)` inside atomic transactions prevents double-voting and concurrent race conditions.

### Honest Academic Limitations (No False Claims)
VoteDin is an **academic SDP 2 demonstration platform** and does **not** claim cryptographic end-to-end verifiability (E2E-V), zero-knowledge proofs, or tamper-proof immunity against a malicious host administrator:
- A malicious user with direct OS/filesystem root access to the central server PC could inspect live network traffic (over LAN HTTP), monitor SQLite write-ahead logs in real time during a low-traffic window, or directly alter `db.sqlite3` on disk.
- If only one voter casts a ballot during an entire 5-minute bucket or entire election, timing/cardinality correlation could infer that single vote.
- SQLite is designed for small-scale academic LAN demonstrations and is not recommended for high-concurrency national or large institutional elections.

---

## 3. Requirements for Real-World Institutional Production Deployment
Before using any voting software for binding real-world institutional elections, the following additional controls are mandatory:
1. **TLS / HTTPS** on all client-server transport (reverse proxy such as Nginx/Caddy with valid certificates).
2. **PostgreSQL** with hardened role permissions, encrypted volumes, and automated off-host encrypted backups.
3. **Independent third-party security audit** and penetration testing.
4. **Formal election governance**, tamper-evident append-only logging (WORM storage), multi-party key ceremonies, and operational monitoring.
