# Live Academic Demonstration Guide — VoteDin (SDP 2)

This guide walks step-by-step through a crisp 8–10 minute live demonstration covering every acceptance criterion.

---

## 1. Pre-Demo Checklist
1. Confirm demo data is seeded (fresh state):
   ```powershell
   .\.venv\Scripts\python.exe manage.py seed_demo --reset
   ```
2. Open `demo_credentials.txt` (gitignored local file) to keep the generated temporary credentials handy.
3. Launch the app:
   - **Single-PC Demo:** Double-click `start_desktop.bat`.
   - **Two-PC LAN Demo:** Run `start_server.bat` on the Server PC, note its LAN IPv4 (e.g., `http://192.168.1.105:8000`), and run `start_client.bat http://192.168.1.105:8000` on the Client PC.

---

## 2. Demonstration Flow

### Act 1 — Visual Polish, Bilingual & Theme Switching (1 min)
1. Show the *Midnight Election* login screen.
2. Toggle **English <-> বাংলা** and **Dark <-> Light** theme to show instant persistence.

### Act 2 — Super Admin & Admin Governance (2 min)
1. Sign in as `superadmin`.
2. Show the **Overview Dashboard** (real DB KPIs, Chart.js turnout bar chart, recent elections, pending verifications).
3. Open **Audit Logs** (show recorded login, seed, and backup events — point out zero ballot choices logged).
4. Open **Settings** and click **Create Backup** -> show the newly validated SQLite backup with SHA-256 checksum.
5. Open **Voters -> Filter Pending**, review `voter_pending` (*Zarin Tasnim*), and click **Approve Verification** (demonstrates the verification workflow!).

### Act 3 — Dynamic Eligibility Engine (2 min)
1. Open **Eligibility** and click **Configure** on:
   - **Scenario A:** *BUBT Central Student Council Election 2026* (Institution = BUBT, Verified = True)
   - **Scenario B:** *CSE Department Executive Committee Election 2026* (Department = CSE, Multiple Choice max 2)
   - **Scenario C:** *CSE Intake 52 Class Representative Election* (Department = CSE **AND** Intake = 52, Ranked Choice IRV)
2. Point out the **Live Eligibility Evaluation** panel showing exactly why each voter is Eligible or Ineligible.

### Act 4 — Ineligible Rejection, Secure Voting & Duplicate Prevention (3 min)
1. Sign out and sign in as `voter_eee52_1` (*Imran Chowdhury*, EEE Intake 52):
   - Open **Available Elections**:
     - Eligible for **Scenario A** (University-wide).
     - Clearly marked **Ineligible** for **Scenario B** (Department CSE) and **Scenario C** (CSE Intake 52) with exact backend reasons!
2. Sign out and sign in as `voter_cse52_1` (*Arafat Hossain*, CSE Intake 52 Verified):
   - Open **Scenario A** (*BUBT Central Student Council*), click **Cast Vote**, select a candidate, review in the **Confirm Your Ballot** modal, and click **Submit Secure Ballot**.
   - Show the **Confirmation Receipt (`VD-...`)** and **My Participation** history (no candidate choice stored or linked!).
   - Try navigating back to vote again -> confirm VoteDin blocks duplicate voting.
   - Optionally also cast a **Ranked Choice (IRV)** ballot in **Scenario C** (`#1`, `#2`, `#3`)!

### Act 5 — Results, IRV Tallying & Official Exports (1–2 min)
1. Open **Results** for *BUBT Programming Club President Election 2025* (Completed & Published) or *CSE Intake 52 CR Election* (Live IRV).
2. Show interactive **Chart.js** bar & doughnut charts and multi-round **IRV elimination breakdown**.
3. Sign in as `admin_rafiq` or `judge_kamrul` and demonstrate **Export CSV**, **Export PDF**, and **Print Report**.
