from core.translations import TRANSLATIONS


def votedin_context(request):
    lang = getattr(request, 'ui_lang', 'en')
    theme = getattr(request, 'ui_theme', 'dark')
    unread_count = 0
    if request.user.is_authenticated:
        try:
            unread_count = request.user.notifications.filter(is_read=False).count()
        except Exception:
            unread_count = 0

    return {
        'ui_lang': lang,
        'ui_theme': theme,
        'tr': TRANSLATIONS.get(lang, TRANSLATIONS['en']),
        'unread_notifications_count': unread_count,
    }
