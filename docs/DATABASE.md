# Database Architecture & Schema Documentation — VoteDin

## 1. Overview
VoteDin uses Django ORM with a normalized relational database schema. For the SDP 2 academic demonstration, the default backend is **SQLite** hosted exclusively on the central server PC. All queries, indexes, constraints, and field types are written using standard Django ORM features so migrating to **PostgreSQL** requires only updating `DB_ENGINE=postgresql` and connection credentials in `.env`.

> **Important Production Note:** SQLite is suitable for local and small-scale academic LAN demonstrations. High-concurrency institutional production deployments should use PostgreSQL with connection pooling and WAL/replication hardening.

---

## 2. Applications & Models

### 2.1 `accounts`
- **`User` (Custom `AbstractUser`)**: Stores `username`, `full_name`, `email` (unique), `role` (`SUPER_ADMIN`, `ADMIN`, `MANAGER`, `JUDGE`, `VOTER`), `profile_photo`, `is_email_verified`, `preferred_theme`, `preferred_language`, and `created_by` (self-FK).
- **`LoginAttempt`**: Tracks authentication attempts (`username`, `ip_address`, `was_successful`, `attempted_at`) for server-side brute-force rate limiting.

### 2.2 `voters`
- **`Institution`**: Academic institution (`name`, `code`, `email_domain`, `is_active`).
- **`Department`**: Belongs to `Institution` (`FK`), unique `(institution, code)`.
- **`VoterProfile`**: One-to-One with `User`. Stores `institution`, `department`, `student_id`, `intake`, `membership_status`, `identity_verification_status`, `verification_document`, `verification_notes`, `rejection_reason`, `verified_by`, and `verified_at`. Conditional `UniqueConstraint(institution, student_id)` when non-empty.

### 2.3 `elections`
- **`Election`**: Core election entity with `title`, `slug` (unique), `description`, `election_type`, `cover_image`, `start_time`, `end_time`, `status`, `voting_method`, `max_choices`, `result_visibility`, `results_published`, `require_verified_identity`, `created_by`, and authorized reopen audit fields (`reopened_reason`, `reopened_by`, `reopened_at`).
- **`ElectionManager`**: Many-to-many join table assigning `MANAGER` users to specific elections with unique `(election, user)`.
- **`ElectionJudge`**: Many-to-many join table assigning `JUDGE` users to specific elections with unique `(election, user)`.

### 2.4 `candidates`
- **`Candidate`**: Belongs to `Election` (`FK`). Stores `full_name`, `photo`, `description`, `affiliation`, `symbol`, `approval_status`, `display_order`. Enforces `UniqueConstraint(election, symbol)` and `UniqueConstraint(election, full_name)`.

### 2.5 `eligibility`
- **`EligibilityRule`**: One-to-One with `Election`. Stores `logic_operator` (`AND`/`OR`), mandatory gates (`require_active_account`, `require_verified_identity`, `require_verified_email`), `use_manual_voter_list`, M2M `allowed_institutions`, M2M `allowed_departments`, `allowed_intakes`, `allowed_student_ids`, `allowed_membership_statuses`, `allowed_email_domains`.
- **`EligibilityCondition`**: Granular custom condition rows (`field_name`, `operator`, `value`) belonging to `EligibilityRule`.
- **`ManualEligibleVoter`**: Explicit whitelist linking `Election` and `User` with unique `(election, voter)`.

### 2.6 `voting` (Secret Ballot Separation)
- **`BallotParticipation`**: Links `Election` and `User` (`voter`) with `voted_at` and unique `receipt_code`. Enforces `UniqueConstraint(election, voter)` to guarantee one vote per voter per election even under concurrent submissions. **Contains NO link to `AnonymousVote` or `Candidate`.**
- **`AnonymousVote`**: UUID primary key (`id`), `election` (`FK`), `ballot_hash` (SHA-256 checksum with random salt), and `cast_bucket` (timestamp coarsened to 5-minute buckets). **Contains NO voter foreign key, username, IP, or receipt code.**
- **`AnonymousVoteSelection`**: Links `AnonymousVote` and `Candidate` with preference `rank`. Enforces `UniqueConstraint(vote, candidate)` and `UniqueConstraint(vote, rank)`.

### 2.7 `notifications` & `audit`
- **`Notification`**: Per-user in-app notifications (`recipient`, `title`, `message`, `category`, `link`, `is_read`, `created_at`).
- **`AuditLog`**: Append-only operational audit trail (`actor`, `actor_username`, `actor_role`, `action`, `target_type`, `target_id`, `summary`, sanitized `metadata`, `ip_address`, `created_at`). Strictly strips passwords, tokens, and candidate choices.
- **`SystemSetting`**: Key-value platform configuration editable by Super Admin.
- **`BackupRecord`**: Tracks timestamped SQLite backups (`filename`, `file_path`, `file_size_bytes`, `sha256_checksum`, `is_valid`, `backup_type`, `created_by`).

---

## 3. Key Integrity & Indexing Design
- Composite indexes on `(role, is_active)`, `(status, start_time, end_time)`, `(identity_verification_status, membership_status)`, `(department, intake)`, `(election, cast_bucket)`, `(candidate, rank)`, and `(recipient, is_read, created_at)`.
- All vote submissions execute inside `django.db.transaction.atomic()` so participation recording and anonymous ballot insertion succeed or roll back together.
