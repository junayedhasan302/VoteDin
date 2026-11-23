from accounts.models import User
from notifications.models import Notification


def notify_user(recipient, title: str, message: str, category=Notification.Category.SYSTEM, link: str = ''):
    if not recipient:
        return None
    return Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        category=category,
        link=link,
    )


def notify_admins(title: str, message: str, category=Notification.Category.SYSTEM, link: str = ''):
    admins = User.objects.filter(
        role__in=[User.Role.SUPER_ADMIN, User.Role.ADMIN],
        is_active=True,
    )
    notifications = [
        Notification(
            recipient=admin,
            title=title,
            message=message,
            category=category,
            link=link,
        )
        for admin in admins
    ]
    if notifications:
        Notification.objects.bulk_create(notifications)
    return len(notifications)


def notify_users_bulk(users, title: str, message: str, category=Notification.Category.ELECTION, link: str = ''):
    notifications = [
        Notification(
            recipient=user,
            title=title,
            message=message,
            category=category,
            link=link,
        )
        for user in users
    ]
    if notifications:
        Notification.objects.bulk_create(notifications)
    return len(notifications)
