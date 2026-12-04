from pathlib import Path
from django.conf import settings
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

    db_cfg = settings.DATABASES.get('default', {})
    db_name = str(db_cfg.get('NAME', ''))
    db_filename = Path(db_name).name if db_name else 'db.sqlite3'
    is_test_db = (db_filename != 'db.sqlite3')

    return {
        'ui_lang': lang,
        'ui_theme': theme,
        'tr': TRANSLATIONS.get(lang, TRANSLATIONS['en']),
        'unread_notifications_count': unread_count,
        'active_db_label': 'Testing DB' if is_test_db else 'Primary DB',
        'active_db_filename': db_filename,
        'is_test_db': is_test_db,
    }
