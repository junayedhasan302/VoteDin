from django.urls import path
from audit import views

app_name = 'audit'

urlpatterns = [
    path('logs/', views.audit_log_list_view, name='audit_logs'),
    path('database/', views.database_management_view, name='database_management'),
    path('settings/', views.system_settings_view, name='system_settings'),
    path('backups/create/', views.create_backup_view, name='create_backup'),
]
