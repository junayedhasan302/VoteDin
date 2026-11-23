"""
VoteDin Local Desktop Application Launcher (PyWebView + Embedded Waitress Server)
Runs Django locally inside a native Windows desktop window.
"""
import argparse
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
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.2)
    return False


def main():
    parser = argparse.ArgumentParser(description='Launch VoteDin Local Desktop Application')
    parser.add_argument('--port', type=int, default=settings.VOTEDIN_PORT, help='Local port (default 8000)')
    parser.add_argument('--host', default='127.0.0.1', help='Bind host (use 0.0.0.0 to also accept LAN clients)')
    args = parser.parse_args()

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
    if not _wait_for_health(f'{base_url}/health/'):
        print('[VoteDin] ERROR: Local VoteDin server failed to start within timeout.')
        server.close()
        sys.exit(1)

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
        try:
            server.close()
        except Exception:
            pass

    window.events.closed += _on_closed
    webview.start()


if __name__ == '__main__':
    main()
