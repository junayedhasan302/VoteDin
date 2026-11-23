# Administrator, Manager & Judge Guide — VoteDin

## 1. Staff Roles Overview
- **Super Admin:** Full system governance, manages Admins/Managers/Judges/Voters, views Audit Logs, edits System Settings, and runs Database Backups.
- **Admin:** Creates/manages elections, candidates, voters, identity verifications, eligibility rules, Manager & Judge assignments, and result publication.
- **Manager:** Manages only their assigned elections, candidates, and eligibility rules.
- **Judge / Observer:** Read-only monitoring of assigned elections, analytics, and official CSV/PDF reports. Cannot vote or alter records.

---

## 2. Managing Voters & Identity Verification
1. Navigate to **Voters** in the sidebar.
2. Filter voters by Department, Intake, Verification Status (`Pending`, `Unverified`, `Verified`, `Rejected`), or Account Status.
3. Click **Register Voter** to provision a voter account directly, or **Institutions & Departments** to manage institutional metadata.
4. Click **Review / Edit** on any pending voter to inspect their Student ID, academic attributes, and uploaded verification document, then click **Approve Verification** or **Reject** with a reason.

---

## 3. Creating & Managing Elections
1. Navigate to **Elections -> Create Election**.
2. Set Title, Election Type, Description, Start/End Date & Time, Voting Method (`Single Choice`, `Multiple Choice`, or `Ranked Choice IRV`), Max Choices, and Result Visibility.
3. Add candidates from the Election Detail page (**+ Add Candidate**). Each candidate requires a unique name and symbol within the election.
4. Configure eligibility via **Eligibility Rules** (see Section 4).
5. Use the **Lifecycle Controls** bar on the Election Detail page to **Publish**, **Pause**, **Resume**, **Mark Completed**, or **Publish Results**.
   - Once ballots exist, `voting_method` and `max_choices` are locked to preserve ballot validity.
   - Reopening a completed election requires **Authorized Reopen** with a mandatory written justification stored in the Audit Log.

---

## 4. Configuring the Dynamic Eligibility Engine
1. Open **Eligibility -> Configure** for any election.
2. Choose the **Logic Operator**:
   - **AND:** Voters must satisfy every configured attribute condition.
   - **OR:** Voters must satisfy at least one configured attribute condition.
3. Configure mandatory security gates (Active Account, Verified Identity, Verified Email).
4. Select Allowed Institutions, Allowed Departments, Intakes/Batches, Membership Statuses, Institutional Email Domains, Student IDs/prefixes (`21225103*`), or enable **Use Manual Voter List**.
5. Optionally add **Custom Condition Clauses** (e.g., `student_id starts_with 2122`).
6. Inspect the **Live Eligibility Evaluation** panel on the right to verify exactly which voters match before publishing!

---

## 5. Assigning Managers & Judges
- Navigate to **Managers** or **Judges** in the sidebar to assign staff accounts to specific elections. Assigned staff automatically receive an in-app notification.

---

## 6. Results, Exports, Audit Logs & Database Backups
- **Results & Reports:** View interactive Chart.js analytics, multi-round IRV elimination tables, download **CSV**, download branded **PDF Reports**, or open the **Print Report** view.
- **Audit Logs (Super Admin):** Filter all security and administrative actions by actor or action type. Individual ballot choices are never logged.
- **Backups (Super Admin):** Open **Settings -> Create Backup** (or run `python manage.py backup_db`). Backups are created safely online via `sqlite3.backup()`, verified with `PRAGMA integrity_check`, fingerprinted with SHA-256, and stored in `backups/` outside public `static/` and `media/`.
