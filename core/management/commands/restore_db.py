import sqlite3
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections
from audit.models import BackupRecord
from audit.services import BackupService


class Command(BaseCommand):
    help = (
        'Safely restores an SQLite backup file after validating its integrity and '
        'creating an automatic pre-restore safety backup of the current database.'
    )

    def add_arguments(self, parser):
        parser.add_argument('backup_file', help='Path or filename (inside BACKUP_DIR) of the .sqlite3 backup to restore.')
        parser.add_argument('--yes', action='store_true', help='Confirm restore without interactive prompt.')

    def handle(self, *args, **options):
        db_cfg = settings.DATABASES['default']
        if 'sqlite3' not in db_cfg['ENGINE']:
            raise CommandError('Built-in restore only applies to SQLite databases.')

        target_db = Path(db_cfg['NAME']).resolve()
        raw_arg = Path(options['backup_file'])
        backup_path = raw_arg if raw_arg.is_absolute() else (BackupService.get_backup_dir() / raw_arg)
        backup_path = backup_path.resolve()

        is_valid, msg = BackupService.validate_sqlite_backup(backup_path)
        if not is_valid:
            raise CommandError(f'Backup file "{backup_path}" failed integrity check: {msg}')

        if not options['yes']:
            confirm = input(
                f'Restore "{backup_path.name}" into "{target_db}"? A pre-restore backup will be created first. [y/N]: '
            )
            if confirm.strip().lower() not in ('y', 'yes'):
                self.stdout.write('Restore cancelled.')
                return

        # 1. Create a pre-restore safety backup if target DB exists
        if target_db.exists():
            pre_rec = BackupService.create_backup(
                backup_type=BackupRecord.BackupType.AUTOMATIC,
                notes=f'Pre-restore safety backup before restoring {backup_path.name}',
            )
            self.stdout.write(f'Pre-restore safety backup created: {pre_rec.filename}')

        # 2. Close Django DB connections so SQLite file is cleanly replaced
        connections.close_all()

        # 3. Copy verified backup into target DB using sqlite3.backup()
        src = sqlite3.connect(str(backup_path))
        dst = sqlite3.connect(str(target_db))
        try:
            with dst:
                src.backup(dst)
        finally:
            dst.close()
            src.close()

        ok, final_msg = BackupService.validate_sqlite_backup(target_db)
        if not ok:
            raise CommandError(f'Post-restore integrity check failed: {final_msg}')

        self.stdout.write(self.style.SUCCESS(f'Database successfully restored from {backup_path.name} (integrity={final_msg}).'))
