# Presentation Slides Outline — VoteDin (SDP 2)

*(A styled PowerPoint deck generated from this outline is saved at `docs/VoteDin_SDP2_Presentation.pptx`.)*

1. **Title Slide:** VoteDin — Online Custom Voting System (SDP 2 Academic Project)
2. **Problem Statement & Motivation:** Challenges in academic university, department, and class representative elections
3. **Project Objectives & Key Features:** End-to-end custom voting platform, 5 roles, dynamic eligibility, secret ballot, bilingual & dual-theme UI
4. **System & LAN Network Architecture:** Central Windows Server (Django + Waitress + SQLite) + PyWebView Desktop & LAN Clients
5. **Five-Role Governance Model:** Super Admin, Admin, Manager, Judge/Observer, Voter (strict server-side authorization)
6. **Database Design & Secret Ballot Separation:** `BallotParticipation` vs. `AnonymousVote` / `AnonymousVoteSelection` (zero voter FK, 5-min coarsened buckets)
7. **Dynamic Eligibility Engine:** Configurable AND/OR logic across Institution, Department, Intake, Student ID, Membership, Email Domain, Custom Clauses & Manual Whitelist
8. **Voting Engine & Counting Algorithms:** Single Choice, Multiple Choice, Ranked Choice (Instant-Runoff Voting multi-round redistribution) + Concurrency Protection
9. **UI/UX Design — Midnight Election:** Minimalist desktop experience, Light/Dark themes, English & Bangla switching, offline-bundled assets
10. **Security, Audit & Backup Architecture:** CSRF, PBKDF2, login rate limiting, sanitized audit logs, online SQLite backup with `PRAGMA integrity_check` & SHA-256
11. **Testing & Verification Summary:** 14/14 automated tests (including 4-thread concurrent vote prevention), 39/39 HTTP 200 endpoint checks, Waitress live verification
12. **Live Demo & Future Scope:** Walkthrough of Scenarios A/B/C, PostgreSQL/HTTPS production roadmap, Q&A
