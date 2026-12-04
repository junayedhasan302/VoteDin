"""
VoteDin Local Desktop Application Launcher (PyWebView + Waitress Server)
Works both from source (`python desktop_launcher.py`) and as a standalone
PyInstaller `.exe` (`VoteDin.exe`) on any Windows PC.
"""
import argparse
import json
import os
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path

if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(getattr(sys, '_MEIPASS', BASE_DIR))
else:
    BASE_DIR = Path(__file__).resolve().parent
    BUNDLE_DIR = BASE_DIR

sys.path.insert(0, str(BUNDLE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'votedin_project.settings')

import django  # noqa: E402
django.setup()

import webview  # noqa: E402
from django.conf import settings  # noqa: E402
from django.core.management import call_command  # noqa: E402
from waitress import create_server  # noqa: E402
from accounts.models import User  # noqa: E402
from votedin_project.wsgi import application  # noqa: E402


def _is_votedin_running(base_url: str, timeout: float = 1.5) -> bool:
    try:
        with urllib.request.urlopen(f'{base_url}/health/', timeout=timeout) as resp:
            if resp.status == 200:
                payload = json.loads(resp.read().decode('utf-8'))
                return payload.get('app') == 'VoteDin'
    except Exception:
        pass
    return False


def _find_available_port(preferred: int) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(('127.0.0.1', preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def _wait_for_health(url: str, timeout: float = 20.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _is_votedin_running(url, timeout=1.5):
            return True
        time.sleep(0.2)
    return False


def _ensure_first_run_superadmin():
    """
    Banglish Beginner Note:
    Notun PC te VoteDin.exe prothom bar open korle jodi DB te kono user na thake,
    tobe automatic ekta initial Super Admin account toiri kore password screen e dekhabe.
    """
    if User.objects.count() == 0:
        import secrets
        pw = f'VoteDin#{secrets.token_hex(4)}'
        User.objects.create_superuser(
            username='superadmin',
            email='superadmin@votedin.local',
            password=pw,
            full_name='VoteDin Super Admin',
            role=User.Role.SUPER_ADMIN,
            is_email_verified=True,
        )
        cred_file = BASE_DIR / 'first_run_admin.txt'
        cred_file.write_text(
            f'VoteDin Initial Super Admin Credentials\nUsername: superadmin\nPassword: {pw}\nPlease change this password after signing in.\n',
            encoding='utf-8',
        )


def main():
    parser = argparse.ArgumentParser(description='Launch VoteDin Local Desktop Application')
    parser.add_argument('--port', type=int, default=settings.VOTEDIN_PORT, help='Local port (default 8000)')
    parser.add_argument('--host', default='127.0.0.1', help='Bind host (use 0.0.0.0 to also accept LAN clients)')
    parser.add_argument('--headless-check', action='store_true', help='Verify server startup without opening GUI window')
    args = parser.parse_args()

    preferred_url = f'http://127.0.0.1:{args.port}'
    server = None

    if _is_votedin_running(preferred_url):
        base_url = preferred_url
        print(f'[VoteDin Desktop] Reusing running VoteDin server at {base_url}')
    else:
        call_command('migrate', verbosity=0)
        _ensure_first_run_superadmin()
        port = _find_available_port(args.port)
        server = create_server(
            application,
            host=args.host,
            port=port,
            threads=settings.VOTEDIN_WAITRESS_THREADS,
        )
        server_thread = threading.Thread(target=server.run, daemon=True)
        server_thread.start()

        base_url = f'http://127.0.0.1:{port}'
        if not _wait_for_health(base_url):
            print('[VoteDin Desktop] ERROR: Local VoteDin server failed to start within timeout.')
            server.close()
            sys.exit(1)

    if args.headless_check:
        print(f'[VoteDin Desktop] Headless check OK at {base_url}')
        if server is not None:
            server.close()
        return

    storage_dir = BASE_DIR / '.webview_profile'
    storage_dir.mkdir(parents=True, exist_ok=True)

    window = webview.create_window(
        title='VoteDin — Online Custom Voting System',
        url=base_url,
        width=1280,
        height=820,
        min_size=(960, 640),
        resizable=True,
        confirm_close=False,
    )

    def _on_closed():
        if server is not None:
            try:
                server.close()
            except Exception:
                pass

    window.events.closed += _on_closed
    webview.start(private_mode=False, storage_path=str(storage_dir))


if __name__ == '__main__':
    main()
