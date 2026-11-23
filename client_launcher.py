"""
VoteDin LAN Desktop Client Launcher (PyWebView)
Connects a client computer to a central VoteDin LAN Server over HTTP.
Does NOT start a local Django server or access any local SQLite database file.
"""
import argparse
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from dotenv import load_dotenv
import webview

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')


def check_server_health(server_url: str, timeout: float = 4.0) -> tuple[bool, str]:
    clean = server_url.rstrip('/')
    health_url = f'{clean}/health/'
    try:
        with urllib.request.urlopen(health_url, timeout=timeout) as resp:
            if resp.status == 200:
                return True, f'Connected to VoteDin server at {clean}'
            return False, f'Server returned HTTP {resp.status}'
    except urllib.error.URLError as exc:
        return False, f'Could not reach {health_url}: {exc.reason}'
    except Exception as exc:
        return False, f'Connection error: {exc}'


def build_offline_html(server_url: str, error_msg: str) -> str:
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="utf-8">
      <title>VoteDin — LAN Connection Setup</title>
      <style>
        body {{ font-family: 'Segoe UI', Inter, sans-serif; background: #071426; color: #F8FAFC; display:flex; align-items:center; justify-content:center; min-height:100vh; margin:0; }}
        .card {{ background:#0B1F3A; border:1px solid rgba(148,163,184,0.22); border-radius:12px; padding:32px; max-width:520px; width:92%; }}
        h1 {{ font-size:20px; margin:0 0 8px; }}
        p {{ color:#94A3B8; font-size:13.5px; line-height:1.5; }}
        .err {{ background:rgba(239,68,68,0.12); border:1px solid rgba(239,68,68,0.35); color:#FCA5A5; padding:12px; border-radius:8px; font-size:13px; margin:16px 0; word-break:break-word; }}
        input {{ width:100%; box-sizing:border-box; padding:10px 12px; border-radius:7px; border:1px solid rgba(148,163,184,0.3); background:#071426; color:#fff; font-size:14px; margin-bottom:12px; }}
        button {{ background:#164B9B; color:#fff; border:none; padding:10px 18px; border-radius:7px; font-size:14px; font-weight:600; cursor:pointer; width:100%; }}
        button:hover {{ background:#3B82F6; }}
        ul {{ color:#94A3B8; font-size:12.5px; padding-left:18px; }}
      </style>
    </head>
    <body>
      <div class="card">
        <h1>VoteDin LAN Client — Server Unreachable</h1>
        <p>Unable to connect to the configured central VoteDin server.</p>
        <div class="err">{error_msg}</div>
        <form onsubmit="event.preventDefault(); window.location.href = document.getElementById('url').value;">
          <label style="font-size:12px;color:#94A3B8;display:block;margin-bottom:4px;">Central Server URL</label>
          <input id="url" type="url" value="{server_url}" required placeholder="http://192.168.1.100:8000">
          <button type="submit">Connect to Server</button>
        </form>
        <p style="margin-top:18px;margin-bottom:6px;"><strong>Troubleshooting checklist:</strong></p>
        <ul>
          <li>Confirm <code>start_server.bat</code> is running on the central server PC.</li>
          <li>Verify both computers are on the same LAN / Wi-Fi subnet.</li>
          <li>Allow TCP port 8000 in Windows Defender Firewall on the server PC.</li>
          <li>Add the server IP to <code>ALLOWED_HOSTS</code> and <code>CSRF_TRUSTED_ORIGINS</code> in server <code>.env</code>.</li>
        </ul>
      </div>
    </body>
    </html>
    """


def main():
    default_url = os.getenv('VOTEDIN_LAN_SERVER_URL', 'http://127.0.0.1:8000')
    parser = argparse.ArgumentParser(description='Launch VoteDin LAN Desktop Client')
    parser.add_argument('--url', default=default_url, help='Central VoteDin server URL, e.g. http://192.168.1.100:8000')
    args = parser.parse_args()

    target_url = args.url.strip().rstrip('/')
    if not target_url.startswith(('http://', 'https://')):
        target_url = 'http://' + target_url

    ok, msg = check_server_health(target_url)
    print(f'[VoteDin Client] {msg}')

    if ok:
        webview.create_window(
            title=f'VoteDin Client — {target_url}',
            url=target_url,
            width=1280,
            height=820,
            min_size=(960, 640),
            resizable=True,
        )
    else:
        webview.create_window(
            title='VoteDin Client — Connection Setup',
            html=build_offline_html(target_url, msg),
            width=680,
            height=540,
            resizable=True,
        )
    webview.start()


if __name__ == '__main__':
    main()
