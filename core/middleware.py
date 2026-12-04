import time
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect


class PreferencesMiddleware:
    """
    1. Enforces server-side idle session timeout (ignoring background /live/ polling).
    2. Syncs UI theme (light/dark) and language (en/bn) between session and authenticated User.

    Banglish Beginner Note:
    - Middleware prottek HTTP request er age run hoy.
    - Background `/live/` polling request asle `last_activity` update kora hoy na,
      ta na hole user PC chhere chole geleo session kokhonoi expire hoto na!
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        is_polling = request.path.startswith('/live/')

        if request.user.is_authenticated:
            idle_limit = getattr(settings, 'SESSION_IDLE_TIMEOUT_SECONDS', 1800)
            now_ts = int(time.time())
            last_activity = request.session.get('last_activity')

            if last_activity is not None and (now_ts - int(last_activity)) > idle_limit:
                logout(request)
                if is_polling:
                    from django.http import JsonResponse
                    return JsonResponse({'authenticated': False, 'reason': 'session_expired'}, status=401)
                messages.info(request, 'Your session expired due to inactivity. Please sign in again.')
                return redirect(f"{settings.LOGIN_URL}?next={request.path}")

            if not is_polling:
                request.session['last_activity'] = now_ts

            theme = request.session.get('ui_theme') or request.user.preferred_theme or 'dark'
            lang = request.session.get('ui_lang') or request.user.preferred_language or settings.DEFAULT_UI_LANGUAGE
            request.session['ui_theme'] = theme
            request.session['ui_lang'] = lang
        else:
            theme = request.session.get('ui_theme', 'dark')
            lang = request.session.get('ui_lang', getattr(settings, 'DEFAULT_UI_LANGUAGE', 'en'))

        request.ui_theme = theme if theme in ('light', 'dark') else 'dark'
        request.ui_lang = lang if lang in ('en', 'bn') else 'en'
        return self.get_response(request)
