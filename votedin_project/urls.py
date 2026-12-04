from django.conf import settings
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.urls import include, path, re_path
from django.views.static import serve


def protected_media_serve(request, path=''):
    normalized = path.replace('\\', '/').lstrip('/')
    if normalized.startswith('verification_docs/'):
        raise PermissionDenied('Verification documents are protected and require authorization.')
    return serve(request, path, document_root=settings.MEDIA_ROOT)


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
    re_path(r'^media/(?P<path>.*)$', protected_media_serve),
]
