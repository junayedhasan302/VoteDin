"""
VoteDin Central LAN Server Launcher (Waitress WSGI)
Hosts Django + SQLite on the central server machine so LAN clients can connect via IP:PORT.
Client machines NEVER touch db.sqlite3 directly.
"""
import argparse
import os
import socket
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'votedin_project.settings')

import django  # noqa: E402
django.setup()

from django.conf import settings  # noqa: E402
from django.core.management import call_command  # noqa: E402
from waitress import serve  # noqa: E402
from audit.models import BackupRecord  # noqa: E402
from audit.services import BackupService  # noqa: E402
from votedin_project.wsgi import application  # noqa: E402


def detect_lan_ips() -> list[str]:
    ips = set()
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith('127.'):
                ips.add(ip)
    except Exception:
        pass
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(('10.255.255.255', 1))
        ip = sock.getsockname()[0]
        if ip and not ip.startswith('127.'):
            ips.add(ip)
        sock.close()
    except Exception:
        pass
    return sorted(ips)


def main():
    parser = argparse.ArgumentParser(description='Start VoteDin Central Waitress Server')
    parser.add_argument('--host', default=settings.VOTEDIN_HOST, help='Bind host (default from .env, e.g. 0.0.0.0)')
    parser.add_argument('--port', type=int, default=settings.VOTEDIN_PORT, help='Bind port (default 8000)')
    parser.add_argument('--threads', type=int, default=settings.VOTEDIN_WAITRESS_THREADS, help='Waitress worker threads')
    parser.add_argument('--no-backup', action='store_true', help='Skip automatic startup backup')
    args = parser.parse_args()

    # Ensure database migrations are up to date
    call_command('migrate', verbosity=0)

    # Automatic startup backup (outside static/media)
    if settings.AUTO_BACKUP_ON_SERVER_START and not args.no_backup and settings.DB_ENGINE == 'sqlite3':
        try:
            rec = BackupService.create_backup(
                backup_type=BackupRecord.BackupType.AUTOMATIC,
                notes='Automatic server startup backup',
            )
            print(f'[VoteDin] Automatic startup backup created: {rec.filename} (valid={rec.is_valid})')
        except Exception as exc:
            print(f'[VoteDin] Warning: automatic startup backup skipped ({exc})')

    lan_ips = detect_lan_ips()
    print('=' * 70)
    print('  VOTEDIN — CENTRAL ELECTION SERVER (WAITRESS WSGI)')
    print('=' * 70)
    print(f'  Listening on : http://{args.host}:{args.port}')
    print(f'  Local URL    : http://127.0.0.1:{args.port}')
    if lan_ips:
        for ip in lan_ips:
            print(f'  LAN Client   : http://{ip}:{args.port}')
    else:
        print('  LAN Client   : Check "ipconfig" for this machine\'s IPv4 address')
    print(f'  Database     : {settings.DATABASES["default"]["NAME"]}')
    print('  Press Ctrl+C to stop the server safely.')
    print('=' * 70)

    serve(
        application,
        host=args.host,
        port=args.port,
        threads=args.threads,
        ident='VoteDin-Server',
    )


if __name__ == '__main__':
    main()
