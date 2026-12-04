"""
VoteDin Local Desktop Application Launcher (PyWebView + Waitress Server)
Reuses an already-running VoteDin server on the configured port if healthy;
otherwise starts an embedded Waitress server and opens a native Windows desktop window
with persistent local storage (for Recent Accounts username-only history).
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

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'votedin_project.settings')

import django  # noqa: E402
django.setup()

import webview  # noqa: E402
from django.conf import settings  # noqa: E402
from django.core.management import call_command  # noqa: E402
from waitress import create_server  # noqa: E402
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


def _wait_for_health(url: str, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _is_votedin_running(url, timeout=1.5):
            return True
        time.sleep(0.2)
    return False


def main():
    parser = argparse.ArgumentParser(description='Launch VoteDin Local Desktop Application')
    parser.add_argument('--port', type=int, default=settings.VOTEDIN_PORT, help='Local port (default 8000)')
    parser.add_argument('--host', default='127.0.0.1', help='Bind host (use 0.0.0.0 to also accept LAN clients)')
    args = parser.parse_args()

    preferred_url = f'http://127.0.0.1:{args.port}'
    server = None

    if _is_votedin_running(preferred_url):
        base_url = preferred_url
        print(f'[VoteDin Desktop] Reusing running VoteDin server at {base_url}')
    else:
        call_command('migrate', verbosity=0)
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
