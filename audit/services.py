import hashlib
import sqlite3
from pathlib import Path
from django.conf import settings
from django.utils import timezone
from accounts.permissions import get_client_ip
from audit.models import AuditLog, BackupRecord

FORBIDDEN_METADATA_KEYS = {
    'password', 'password1', 'password2', 'secret', 'token', 'session_key',
    'candidate_id', 'candidate_ids', 'selected_candidates', 'ranked_choices',
    'ballot_choices', 'selections',
}


def _sanitize_metadata(data):
    if not isinstance(data, dict):
        return {}
    cleaned = {}
    for k, v in data.items():
        if str(k).lower() in FORBIDDEN_METADATA_KEYS:
            continue
        if isinstance(v, dict):
            cleaned[k] = _sanitize_metadata(v)
        elif isinstance(v, (str, int, float, bool)) or v is None:
            cleaned[k] = v
        else:
            cleaned[k] = str(v)
    return cleaned


def log_audit(
    action: str,
    summary: str,
    actor=None,
    target_type: str = '',
    target_id='',
    metadata: dict | None = None,
    request=None,
):
    """
    Records an administrative or security audit event.
    Strictly strips sensitive keys (passwords, tokens, secret ballot choices).

    Banglish Beginner Note:
    - Audit log e kokhonoi user er password, session token, ba voter kon candidate ke
      vote diyeche seta save kora jabe na. `_sanitize_metadata()` sei key gula bad dey.
    """
    ip_address = get_client_ip(request) if request else None
    actor_user = actor if (actor and getattr(actor, 'is_authenticated', False)) else None
    return AuditLog.objects.create(
        actor=actor_user,
        actor_username=actor_user.username if actor_user else 'system',
        actor_role=actor_user.role if actor_user else 'SYSTEM',
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id else '',
        summary=summary,
        metadata=_sanitize_metadata(metadata or {}),
        ip_address=ip_address,
    )


class BackupService:
    """
    Performs safe online SQLite backups using sqlite3.Connection.backup(),
    validates backup integrity via PRAGMA integrity_check, and stores backups
    strictly outside public static/ and media/ directories.
    """

    @staticmethod
    def get_backup_dir() -> Path:
        backup_dir = Path(settings.BACKUP_DIR)
        backup_dir.mkdir(parents=True, exist_ok=True)
        return backup_dir

    @staticmethod
    def _compute_sha256(file_path: Path) -> str:
        digest = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(65536), b''):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def validate_sqlite_backup(file_path: Path) -> tuple[bool, str]:
        if not file_path.exists() or file_path.stat().st_size == 0:
            return False, 'Backup file does not exist or is empty.'
        conn = None
        try:
            conn = sqlite3.connect(str(file_path))
            cursor = conn.execute('PRAGMA integrity_check;')
            result = cursor.fetchone()
            if result and result[0] == 'ok':
                return True, 'ok'
            return False, str(result)
        except Exception as exc:
            return False, str(exc)
        finally:
            if conn:
                conn.close()

    @classmethod
    def create_backup(cls, created_by=None, backup_type=BackupRecord.BackupType.MANUAL, notes='', request=None):
        db_cfg = settings.DATABASES['default']
        if 'sqlite3' not in db_cfg['ENGINE']:
            raise RuntimeError('Built-in SQLite backup applies to SQLite deployments; use pg_dump for PostgreSQL.')

        source_path = Path(db_cfg['NAME'])
        if not source_path.exists():
            raise FileNotFoundError(f'Database file not found at {source_path}')

        backup_dir = cls.get_backup_dir()
        timestamp = timezone.localtime().strftime('%Y%m%d_%H%M%S')
        filename = f'votedin_backup_{timestamp}_{backup_type.lower()}.sqlite3'
        dest_path = backup_dir / filename

        # Online backup safe while server is running
        src_conn = sqlite3.connect(str(source_path))
        dst_conn = sqlite3.connect(str(dest_path))
        try:
            with dst_conn:
                src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
            src_conn.close()

        is_valid, check_msg = cls.validate_sqlite_backup(dest_path)
        checksum = cls._compute_sha256(dest_path)
        size_bytes = dest_path.stat().st_size

        record = BackupRecord.objects.create(
            filename=filename,
            file_path=str(dest_path),
            file_size_bytes=size_bytes,
            sha256_checksum=checksum,
            is_valid=is_valid,
            backup_type=backup_type,
            notes=notes or (f'Integrity check: {check_msg}'),
            created_by=created_by if (created_by and getattr(created_by, 'is_authenticated', False)) else None,
        )

        log_audit(
            action='BACKUP_CREATED',
            summary=f'Created {backup_type.lower()} database backup {filename} (valid={is_valid}).',
            actor=created_by,
            target_type='BackupRecord',
            target_id=record.pk,
            metadata={'filename': filename, 'size_bytes': size_bytes, 'is_valid': is_valid},
            request=request,
        )
        return record
