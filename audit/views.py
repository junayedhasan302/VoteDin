from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import redirect, render

from accounts.models import User
from accounts.permissions import super_admin_required
from audit.models import AuditLog, BackupRecord, SystemSetting
from audit.services import BackupService, log_audit
from elections.models import Election
from voting.models import AnonymousVote


@super_admin_required
def audit_log_list_view(request):
    qs = AuditLog.objects.select_related('actor').all()
    q = request.GET.get('q', '').strip()
    action_filter = request.GET.get('action', '').strip()

    if q:
        qs = qs.filter(
            Q(summary__icontains=q)
            | Q(actor_username__icontains=q)
            | Q(action__icontains=q)
            | Q(target_type__icontains=q)
        )
    if action_filter:
        qs = qs.filter(action=action_filter)

    actions = AuditLog.objects.values_list('action', flat=True).distinct().order_by('action')
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_panel/audit_logs.html', {
        'active_nav': 'audit',
        'page_obj': page_obj,
        'actions': actions,
        'q': q,
        'action_filter': action_filter,
    })


@super_admin_required
def system_settings_view(request):
    default_keys = [
        ('organization_name', 'VoteDin Academic Election Authority', 'Displayed institution or election body name'),
        ('support_email', 'election-office@votedin.local', 'Contact email for voter verification inquiries'),
        ('default_language', settings.DEFAULT_UI_LANGUAGE, 'Default UI language (en or bn)'),
        ('allow_self_registration', 'true', 'Allow voters to self-register accounts (true/false)'),
    ]
    for key, val, desc in default_keys:
        SystemSetting.objects.get_or_create(key=key, defaults={'value': val, 'description': desc})

    if request.method == 'POST' and request.POST.get('action') == 'save_settings':
        for setting in SystemSetting.objects.all():
            new_val = request.POST.get(f'setting_{setting.key}')
            if new_val is not None and new_val != setting.value:
                setting.value = new_val.strip()
                setting.updated_by = request.user
                setting.save()
        log_audit(
            action='SYSTEM_SETTINGS_UPDATED',
            summary='Super Admin updated system settings.',
            actor=request.user,
            target_type='SystemSetting',
            request=request,
        )
        messages.success(request, 'System settings updated successfully.')
        return redirect('audit:system_settings')

    backups = BackupRecord.objects.select_related('created_by')[:15]
    sys_stats = {
        'total_users': User.objects.count(),
        'super_admins': User.objects.filter(role=User.Role.SUPER_ADMIN).count(),
        'admins': User.objects.filter(role=User.Role.ADMIN).count(),
        'managers': User.objects.filter(role=User.Role.MANAGER).count(),
        'judges': User.objects.filter(role=User.Role.JUDGE).count(),
        'voters': User.objects.filter(role=User.Role.VOTER).count(),
        'elections': Election.objects.count(),
        'ballots': AnonymousVote.objects.count(),
        'backup_dir': str(settings.BACKUP_DIR),
        'db_engine': settings.DB_ENGINE,
        'host_port': f'{settings.VOTEDIN_HOST}:{settings.VOTEDIN_PORT}',
    }

    return render(request, 'admin_panel/settings.html', {
        'active_nav': 'settings',
        'settings_list': SystemSetting.objects.all(),
        'backups': backups,
        'sys_stats': sys_stats,
    })


@super_admin_required
def create_backup_view(request):
    if request.method == 'POST':
        try:
            record = BackupService.create_backup(
                created_by=request.user,
                backup_type=BackupRecord.BackupType.MANUAL,
                request=request,
            )
            messages.success(
                request,
                f'Database backup "{record.filename}" created and validated (SHA-256: {record.sha256_checksum[:12]}…).',
            )
        except Exception as exc:
            messages.error(request, f'Backup failed: {exc}')
    return redirect('audit:system_settings')
