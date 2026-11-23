from django import template
from core.translations import translate

register = template.Library()


@register.simple_tag(takes_context=True)
def t(context, key):
    lang = context.get('ui_lang', 'en')
    return translate(key, lang)


@register.filter
def status_badge(status):
    mapping = {
        'ACTIVE': 'badge-status-active',
        'PUBLISHED': 'badge-status-active',
        'UPCOMING': 'badge-status-upcoming',
        'DRAFT': 'badge-status-draft',
        'PAUSED': 'badge-status-paused',
        'COMPLETED': 'badge-status-completed',
        'CANCELLED': 'badge-status-cancelled',
        'VERIFIED': 'badge-status-active',
        'APPROVED': 'badge-status-active',
        'PENDING': 'badge-status-paused',
        'UNVERIFIED': 'badge-status-draft',
        'REJECTED': 'badge-status-cancelled',
        'WITHDRAWN': 'badge-status-cancelled',
    }
    return mapping.get(str(status).upper(), 'badge-status-draft')


@register.filter
def role_badge(role):
    mapping = {
        'SUPER_ADMIN': 'badge-role-super',
        'ADMIN': 'badge-role-admin',
        'MANAGER': 'badge-role-manager',
        'JUDGE': 'badge-role-judge',
        'VOTER': 'badge-role-voter',
    }
    return mapping.get(str(role).upper(), 'badge-role-voter')


@register.filter
def get_item(dictionary, key):
    if isinstance(dictionary, dict):
        return dictionary.get(key)
    return None
