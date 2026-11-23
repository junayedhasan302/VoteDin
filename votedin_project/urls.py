from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('', include('core.urls')),
    path('accounts/', include('accounts.urls')),
    path('admin-panel/', include('elections.urls')),
    path('admin-panel/candidates/', include('candidates.urls')),
    path('admin-panel/voters/', include('voters.urls')),
    path('admin-panel/eligibility/', include('eligibility.urls')),
    path('admin-panel/audit/', include('audit.urls')),
    path('results/', include('results.urls')),
    path('voter/', include('voting.urls')),
    path('notifications/', include('notifications.urls')),
    # Serve media uploads cleanly under Waitress (DEBUG=False) for Desktop & LAN demonstration.
    # Backups live outside MEDIA_ROOT in settings.BACKUP_DIR and are never exposed.
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
