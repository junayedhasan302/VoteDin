# Installation, Configuration & LAN Setup Guide — VoteDin

## 1. Prerequisites
- **Operating System:** Windows 10 / 11 (64-bit) with WebView2 Runtime (built into modern Windows 10/11).
- **Python:** Python 3.14.10 (verified compatible with Django 6.1.3, Waitress 3.0.2, PyWebView 6.2.1, Pillow 13.0.0, ReportLab 5.1.0).
- **Git:** Git 2.51+ (optional, for version control).

---

## 2. Project Installation

Open PowerShell in `D:\SDP-2\VoteDin`:

```powershell
# 1. Create virtual environment
python -m venv .venv

# 2. Install verified dependencies
.\.venv\Scripts\pip.exe install -r requirements.txt

# 3. Create .env from template
Copy-Item .env.example .env
```

Generate a secure Django `SECRET_KEY` and place it in `.env`:
```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(54))"
```

### Initialize Database & Static Files
```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
```

### Load Demo Dataset (Optional for Academic Demo)
```powershell
.\.venv\Scripts\python.exe manage.py seed_demo --reset
```
Generated demo credentials are stored locally in the gitignored file `demo_credentials.txt`.

---

## 3. Running VoteDin

### Option A: Browser Mode (Local Development Server)
Double-click `start_browser.bat` or run:
```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```
Then open `http://127.0.0.1:8000` in Chrome/Edge.
> **Testing multiple voter accounts:** Browser tabs in the same profile share one login session. To test two accounts simultaneously, open an Incognito/Private window or a second browser profile.

### Option B: Local Desktop Application (PyWebView)
Double-click `start_desktop.bat` or run:
```powershell
.\.venv\Scripts\python.exe desktop_launcher.py
```
If a VoteDin server is already running on port `8000`, `desktop_launcher.py` automatically reuses it instead of starting a conflicting second server.

### Option C: Isolated Clean Testing Database (Zero Demo Data)
To test the complete workflow from an empty database (with only 1 Super Admin and zero sample elections/voters) without touching `db.sqlite3`:
```powershell
.\.venv\Scripts\python.exe scripts\init_clean_test_db.py --db db_test_clean.sqlite3
$env:DB_NAME="db_test_clean.sqlite3"
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### Option D: Multi-Computer LAN Demonstration

#### Step 1 — Configure the Central Server PC
1. Find the server's LAN IPv4 address:
   ```powershell
   ipconfig
   ```
   Example: `192.168.1.105`
2. Edit `.env` on the Server PC:
   ```ini
   DEBUG=False
   ALLOWED_HOSTS=127.0.0.1,localhost,192.168.1.105
   CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000,http://192.168.1.105:8000
   VOTEDIN_HOST=0.0.0.0
   VOTEDIN_PORT=8000
   ```
3. Allow TCP Port `8000` on **Private networks only** in Windows Defender Firewall (run PowerShell as Administrator):
   ```powershell
   .\scripts\configure_firewall.ps1 -Port 8000
   ```
   Or manually: *Windows Defender Firewall -> Advanced Settings -> Inbound Rules -> New Rule -> Port -> TCP 8000 -> Allow -> Private profile only*.
4. Start the central Waitress server by double-clicking `start_server.bat` or running:
   ```powershell
   .\.venv\Scripts\python.exe server_launcher.py
   ```

#### Step 2 — Connect From Client Computers on the Same LAN
- **Desktop Client Window:**
  ```powershell
  .\start_client.bat http://192.168.1.105:8000
  ```
  (Or set `VOTEDIN_LAN_SERVER_URL=http://192.168.1.105:8000` in the client's `.env` and run `start_client.bat`.)
- **Any LAN Web Browser:** Navigate directly to `http://192.168.1.105:8000`.

---

## 4. LAN Connection Troubleshooting

| Symptom | Cause & Fix |
|---|---|
| Client shows "Server Unreachable" | Confirm `start_server.bat` is running on the server PC and both PCs are on the same Wi-Fi/Ethernet subnet. Test `ping <SERVER_IP>`. |
| Connection times out from another PC | Windows Firewall is blocking port 8000. Run `scripts/configure_firewall.ps1` as Administrator and confirm your Wi-Fi network profile is set to **Private** (not Public). |
| `400 Bad Request` on LAN access | Add the server's IPv4 address to `ALLOWED_HOSTS` in `.env` and restart `server_launcher.py`. |
| `403 CSRF Verification Failed` when logging in from LAN client | Add `http://<SERVER_IP>:8000` to `CSRF_TRUSTED_ORIGINS` in `.env` and restart `server_launcher.py`. |
| Port 8000 already in use | Change `VOTEDIN_PORT=8080` in `.env` (or pass `--port 8080`) and update firewall rule accordingly. |
