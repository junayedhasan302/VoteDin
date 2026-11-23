from django.core.management.base import BaseCommand
from audit.models import BackupRecord
from audit.services import BackupService


class Command(BaseCommand):
    help = 'Creates and validates a timestamped SQLite backup in BACKUP_DIR.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            choices=['MANUAL', 'AUTOMATIC'],
            default='MANUAL',
            help='Backup type tag.',
        )

    def handle(self, *args, **options):
        btype = (
            BackupRecord.BackupType.AUTOMATIC
            if options['type'] == 'AUTOMATIC'
            else BackupRecord.BackupType.MANUAL
        )
        record = BackupService.create_backup(backup_type=btype)
        self.stdout.write(
            self.style.SUCCESS(
                f'Backup created: {record.filename} ({record.file_size_bytes} bytes, valid={record.is_valid}, sha256={record.sha256_checksum[:16]}...)'
            )
        )
