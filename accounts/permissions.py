from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from accounts.models import User


def get_client_ip(request):
    if not request:
        return None
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def role_required(*allowed_roles):
    """
    Server-side role guard. Always verifies authenticated user role on every request.

    Banglish Beginner Note:
    - Sudhu HTML template e button hide korlei security hoy na! Keu URL likhe direct
      access korte pare. Tai prottek sensitive view er upore @role_required/@admin_required
      use korte hoy.
    - @login_required age check kore user logged-in kina, tarpor role check hoy.
    """
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if user.is_superuser and User.Role.SUPER_ADMIN in allowed_roles:
                return view_func(request, *args, **kwargs)
            if user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied('You do not have permission to access this resource.')
        return _wrapped
    return decorator


def super_admin_required(view_func):
    return role_required(User.Role.SUPER_ADMIN)(view_func)


def admin_required(view_func):
    return role_required(User.Role.SUPER_ADMIN, User.Role.ADMIN)(view_func)


def staff_portal_required(view_func):
    return role_required(
        User.Role.SUPER_ADMIN,
        User.Role.ADMIN,
        User.Role.MANAGER,
        User.Role.JUDGE,
    )(view_func)


def voter_required(view_func):
    return role_required(User.Role.VOTER)(view_func)


def can_manage_election(user, election) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_admin_role:
        return True
    if user.is_manager_role:
        return election.manager_assignments.filter(user=user).exists()
    return False


def can_observe_election(user, election) -> bool:
    if can_manage_election(user, election):
        return True
    if user and user.is_authenticated and user.is_judge_role:
        return election.judge_assignments.filter(user=user).exists()
    return False


def get_accessible_elections_for_staff(user, queryset=None):
    from elections.models import Election
    qs = queryset if queryset is not None else Election.objects.all()
    if user.is_admin_role:
        return qs
    if user.is_manager_role:
        return qs.filter(manager_assignments__user=user).distinct()
    if user.is_judge_role:
        return qs.filter(judge_assignments__user=user).distinct()
    return qs.none()
