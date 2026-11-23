from django.contrib import admin
from audit.models import AuditLog, BackupRecord, SystemSetting


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'actor_username', 'actor_role', 'target_type', 'created_at')
    list_filter = ('action', 'actor_role')
    search_fields = ('summary', 'actor_username')
    readonly_fields = ('actor', 'actor_username', 'actor_role', 'action', 'target_type', 'target_id', 'summary', 'metadata', 'ip_address', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = ('key', 'value', 'updated_by', 'updated_at')


@admin.register(BackupRecord)
class BackupRecordAdmin(admin.ModelAdmin):
    list_display = ('filename', 'backup_type', 'file_size_bytes', 'is_valid', 'created_at')
