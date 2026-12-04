"""
Initialize a clean, isolated SQLite testing database for VoteDin.
Safety guarantees:
- Refuses to overwrite or touch the default production database (db.sqlite3).
- Creates ONLY one Super Admin account and zero sample elections, candidates, voters, or votes.
- Outputs the generated Super Admin password once (or uses --password if provided) and writes
  no secrets to tracked files.
"""
import argparse
import os
import secrets
import string
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _gen_password(length: int = 14) -> str:
    chars = string.ascii_letters + string.digits + '!@#%'
    return ''.join(secrets.choice(chars) for _ in range(length))


def main():
    parser = argparse.ArgumentParser(description='Create an isolated clean VoteDin testing database.')
    parser.add_argument(
        '--db',
        default='db_test_clean.sqlite3',
        help='Target SQLite file path (default: db_test_clean.sqlite3). Cannot be db.sqlite3.',
    )
    parser.add_argument('--username', default='superadmin', help='Super Admin username (default: superadmin)')
    parser.add_argument('--email', default='superadmin@votedin.local', help='Super Admin email')
    parser.add_argument('--full-name', default='System Super Admin', help='Super Admin full name')
    parser.add_argument('--password', default='', help='Optional explicit password; random strong password if omitted.')
    parser.add_argument('--overwrite', action='store_true', help='Replace the target test DB if it already exists.')
    args = parser.parse_args()

    target = Path(args.db)
    if not target.is_absolute():
        target = BASE_DIR / target
    target = target.resolve()

    prod_db = (BASE_DIR / 'db.sqlite3').resolve()
    if target == prod_db:
        print('ERROR: Refusing to initialize or overwrite the primary database (db.sqlite3).', file=sys.stderr)
        sys.exit(2)

    if target.exists():
        if not args.overwrite:
            print(f'ERROR: Target test database "{target}" already exists. Pass --overwrite to recreate it.', file=sys.stderr)
            sys.exit(1)
        target.unlink()

    env = os.environ.copy()
    env['DB_ENGINE'] = 'sqlite3'
    env['DB_NAME'] = str(target)
    env['DJANGO_SETTINGS_MODULE'] = 'votedin_project.settings'

    py_exe = sys.executable

    print(f'Initializing clean test database at: {target}')
    subprocess.run([py_exe, str(BASE_DIR / 'manage.py'), 'migrate', '--noinput'], env=env, check=True)

    pw = args.password.strip() or _gen_password()
    bootstrap_code = (
        'import os, django; '
        'os.environ.setdefault("DJANGO_SETTINGS_MODULE", "votedin_project.settings"); '
        'django.setup(); '
        'from accounts.models import User; '
        f'User.objects.create_superuser(username={args.username!r}, email={args.email!r}, '
        f'password={pw!r}, full_name={args.full_name!r}, role=User.Role.SUPER_ADMIN, is_email_verified=True)'
    )
    subprocess.run([py_exe, '-c', bootstrap_code], env=env, check=True)

    print('')
    print('Clean test database initialized successfully.')
    print(f'  Database file : {target}')
    print(f'  Super Admin   : {args.username}')
    if not args.password:
        print(f'  Password      : {pw}  (save now; not written to disk)')
    print('')
    print('To run VoteDin against this isolated testing database:')
    print(f'  $env:DB_NAME="{target.name}"; .\\.venv\\Scripts\\python.exe manage.py runserver 127.0.0.1:8000')


if __name__ == '__main__':
    main()
