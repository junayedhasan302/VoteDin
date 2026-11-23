from django.conf import settings


class PreferencesMiddleware:
    """
    Syncs UI theme (light/dark) and language (en/bn) between session and authenticated User.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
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
