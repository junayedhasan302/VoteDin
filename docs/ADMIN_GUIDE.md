# Administrator, Manager & Judge Guide — VoteDin

## 1. Staff Roles Overview
- **Super Admin:** Full system governance — Dashboard, Elections, Voters, Candidates, Results, User Management, Reports, Activity Logs, Database & Backup, Settings.
- **Admin:** Creates/manages elections, candidates, voters, approvals, eligibility, Manager & Judge assignments, result publication, and reports.
- **Manager:** Manages only their assigned elections and candidates (until voting opens). Cannot change result visibility or system settings.
- **Judge / Observer:** Read-only monitoring of assigned elections, analytics, and official CSV/PDF reports. Cannot vote or edit records.

---

## 2. Complete Super Admin / Admin Election Workflow (Step-by-Step)

1. **Log In:** Sign in on the Login page (`superadmin` or an Admin account). Your Dashboard shows all election, voter, candidate, and activity metrics plus a **Create Election** button.
2. **Create Election (Draft):**
   - Click **Elections -> Create Election**.
   - Enter Title, Type, Description, Start/End Date & Time, Voting Method (`Single Choice`, `Multiple Choice`, or `Ranked Choice IRV`), and Result Visibility.
   - Choose a simple **Who Can Vote?** preset (*All Approved Voters*, *Specific Institution*, *Specific Department*, *Specific Department & Intake*, or *Manually Selected Voters*).
   - Click **Create Draft Election**. New elections always start safely as a **Draft**.
3. **Add Candidates:**
   - From the Election page, click **+ Add Candidate**.
   - Enter Candidate Name, optional Symbol (auto-generated like `C-01` if left blank), Affiliation, Description, and Photo.
   - *Note:* Candidates are locked once voting starts or ballots exist.
4. **Create or Approve Voters:**
   - Open **Voters** in the sidebar.
   - Approve pending self-registrations directly with the **Approve** button, or click **Review / Edit** to inspect their Student ID and protected verification document (`/admin-panel/voters/<id>/document/`), or **Reject** with a reason.
   - Voter statuses: **Registered**, **Pending Approval**, **Approved**, **Rejected**, **Suspended**.
5. **Fine-Tune Eligibility (Optional):**
   - Click **Who Can Vote** on the Election page to configure advanced `AND`/`OR` rules, student ID prefixes, email domains, custom clauses, or manual whitelists and preview the exact matched voters.
6. **Open Election:**
   - Click **Open Election** on the Election page.
   - VoteDin runs pre-flight checks (`>= 1` approved candidate, `>= 1` eligible voter, valid schedule, openable state).
   - Optionally check **Start voting immediately**, then click **Confirm & Open Election**.
7. **Monitor Voting:**
   - Watch turnout and dashboard metrics update automatically every 30 seconds (no voter identities or individual choices are ever shown).
   - Pause/Resume voting if needed.
8. **Close Election:**
   - Click **Close Election** (or wait for `end_time` to pass). New votes are immediately rejected.
9. **Preview & Publish Results:**
   - Click **Preview & Publish Results**.
   - Verify the **Ballot Reconciliation** (`Participation Records == Anonymous Ballots`), candidate-wise totals, and turnout, then click **Confirm & Publish Official Results**.
   - Unpublished results remain hidden from ordinary voters.
10. **View & Export Reports:**
    - Open **Results** or **Reports** to view interactive Chart.js analytics, multi-round IRV elimination tables, and export **CSV**, **PDF**, or **Print Report**.

---

## 3. Database & Backup Management (Super Admin)
- Open **Database & Backup** in the sidebar to see:
  - Active database mode (`Primary DB` vs `Testing DB`), file path, status, and size.
  - Row counts across all core tables and live Participation vs. Anonymous Ballot reconciliation.
  - **Run Integrity Check** (`PRAGMA integrity_check`) and **Create Backup** (online `sqlite3.backup()` stored in `backups/` outside public `static/` and `media/`).
- **Safe CLI Restore:** Stop the server, then run:
  ```powershell
  .\.venv\Scripts\python.exe manage.py restore_db <backup_filename.sqlite3>
  ```
  *(Automatically creates a pre-restore safety backup before restoring.)*
