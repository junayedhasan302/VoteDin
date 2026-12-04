# Voter User Guide — VoteDin

## 1. Getting Started
1. Open the VoteDin desktop app (`start_desktop.bat` locally or `start_client.bat http://<SERVER_IP>:8000` on a LAN client PC), or open `http://127.0.0.1:8000` in your browser.
2. Switch between **English / বাংলা** or **Dark / Light** theme anytime from the top bar.

---

## 2. Voter Registration & Approval
1. On the Sign In page, click **Create Voter Account**.
2. Fill in your Full Name, Username, Email, Institution, Department, Student ID, Intake/Batch, and a password (minimum 8 characters).
   - If you provide your Student ID during registration, your account is automatically submitted as **Pending Approval**.
   - Otherwise your account starts as **Registered**, and you can submit your Student ID / document later from **Profile**.
3. Once an Administrator approves your account (**Approved**), you can vote in all elections matching your eligibility.

---

## 3. Recent Accounts (Quick Login)
- After signing in, VoteDin remembers **only your username/email** locally in your browser (`localStorage`) so you can switch between accounts quickly.
- Clicking a recent account fills the username field and lets you enter your password (or use your browser's own password manager).
- **No passwords or hashes are ever saved by VoteDin.** You can remove any entry (`×`) or click **Clear all** anytime.

---

## 4. Viewing Eligible Elections & Casting Your Vote
1. Your **Home** page shows **Elections You Can Vote In** first (with unrelated campus elections tucked neatly below).
2. Click **Cast Vote** on an open eligible election.
3. Follow the numbered **How to Vote** instructions:
   - **Single Choice:** Pick 1 candidate.
   - **Multiple Choice:** Pick up to the stated maximum number of candidates.
   - **Ranked Choice (IRV):** Rank candidates starting at `#1` with no duplicates or skipped numbers.
4. Click **Review & Confirm Ballot**, verify your selection, and click **Submit Secure Ballot**.
5. Save your **Confirmation Code** (`VD-XXXXXXXXXXXX`). Your ballot is stored anonymously with no link to your identity and cannot be changed.

---

## 5. My Votes & Published Results
- **My Votes:** Lists all elections you have participated in and their confirmation codes (never shows candidate choices).
- **Results:** Displays official results once an Administrator closes the election and publishes them (or live results if the election is explicitly configured for live aggregation).
- **Testing Multiple Voter Accounts:** Tabs in the same browser profile share one login session. To test two voters simultaneously, use an Incognito/Private window or a second browser profile.
