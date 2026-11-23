from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.forms import (
    LoginForm,
    StaffUserCreateForm,
    StaffUserRoleForm,
    StyledPasswordChangeForm,
    VoterRegistrationForm,
)
from accounts.models import LoginAttempt, User
from accounts.permissions import get_client_ip, super_admin_required
from audit.services import log_audit
from notifications.models import Notification
from notifications.services import notify_admins, notify_user
from voters.models import VoterProfile


def _is_rate_limited(username: str, ip_address: str | None) -> bool:
    max_attempts = getattr(settings, 'LOGIN_RATE_LIMIT_MAX_ATTEMPTS', 5)
    window_secs = getattr(settings, 'LOGIN_RATE_LIMIT_WINDOW_SECONDS', 300)
    cutoff = timezone.now() - timedelta(seconds=window_secs)
    recent_failures = LoginAttempt.objects.filter(
        was_successful=False,
        attempted_at__gte=cutoff,
    ).filter(Q(username__iexact=username) | Q(ip_address=ip_address)).count()
    return recent_failures >= max_attempts


def login_view(request):
    if request.user.is_authenticated:
        return redirect('core:dashboard_router')

    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        raw_identifier = form.cleaned_data['username'].strip()
        password = form.cleaned_data['password']
        ip_address = get_client_ip(request)

        if _is_rate_limited(raw_identifier, ip_address):
            messages.error(
                request,
                'Too many failed sign-in attempts. Please wait a few minutes and try again.',
            )
            log_audit(
                action='LOGIN_RATE_LIMITED',
                summary=f'Rate limit blocked login attempt for "{raw_identifier}".',
                metadata={'username': raw_identifier},
                request=request,
            )
            return render(request, 'accounts/login.html', {'form': form}, status=429)

        # Allow sign-in via username or email
        resolved_username = raw_identifier
        if '@' in raw_identifier:
            matched_user = User.objects.filter(email__iexact=raw_identifier).first()
            if matched_user:
                resolved_username = matched_user.username

        user = authenticate(request, username=resolved_username, password=password)
        if user is not None:
            if not user.is_active:
                LoginAttempt.objects.create(username=raw_identifier, ip_address=ip_address, was_successful=False)
                messages.error(request, 'Your account is currently deactivated. Contact an administrator.')
                return render(request, 'accounts/login.html', {'form': form})

            LoginAttempt.objects.create(username=user.username, ip_address=ip_address, was_successful=True)
            login(request, user)
            request.session['ui_theme'] = user.preferred_theme
            request.session['ui_lang'] = user.preferred_language

            log_audit(
                action='USER_LOGIN',
                summary=f'User {user.username} ({user.role}) signed in.',
                actor=user,
                target_type='User',
                target_id=user.pk,
                request=request,
            )
            next_url = request.GET.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect('core:dashboard_router')
        else:
            LoginAttempt.objects.create(username=raw_identifier, ip_address=ip_address, was_successful=False)
            messages.error(request, 'Invalid username/email or password.')

    return render(request, 'accounts/login.html', {'form': form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('core:dashboard_router')

    form = VoterRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        user.role = User.Role.VOTER
        user.email = form.cleaned_data['email'].strip().lower()
        user.is_active = True
        user.save()

        profile = VoterProfile.objects.create(
            user=user,
            institution=form.cleaned_data.get('institution'),
            department=form.cleaned_data.get('department'),
            student_id=(form.cleaned_data.get('student_id') or '').strip(),
            intake=(form.cleaned_data.get('intake') or '').strip(),
            membership_status=VoterProfile.MembershipStatus.ACTIVE,
            identity_verification_status=VoterProfile.VerificationStatus.UNVERIFIED,
        )

        notify_user(
            recipient=user,
            title='Welcome to VoteDin — Complete Identity Verification',
            message='Your voter account has been created. Please submit your identity verification details in your Profile to participate in restricted elections.',
            category=Notification.Category.VERIFICATION,
            link='/voter/profile/',
        )
        notify_admins(
            title='New Voter Registered',
            message=f'{user.display_name} ({user.username}) registered as a new voter.',
            category=Notification.Category.VERIFICATION,
            link=f'/admin-panel/voters/{profile.pk}/',
        )
        log_audit(
            action='VOTER_SELF_REGISTERED',
            summary=f'Voter {user.username} self-registered (status: unverified).',
            actor=user,
            target_type='User',
            target_id=user.pk,
            request=request,
        )
        messages.success(
            request,
            'Registration successful! You can now sign in and submit your identity details for verification.',
        )
        return redirect('accounts:login')

    return render(request, 'accounts/register.html', {'form': form})


@login_required
def logout_view(request):
    if request.method == 'POST':
        user = request.user
        log_audit(
            action='USER_LOGOUT',
            summary=f'User {user.username} signed out.',
            actor=user,
            target_type='User',
            target_id=user.pk,
            request=request,
        )
        logout(request)
        messages.info(request, 'You have signed out safely.')
        return redirect('accounts:login')
    return redirect('core:dashboard_router')


@login_required
def password_change_view(request):
    form = StyledPasswordChangeForm(request.user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        log_audit(
            action='PASSWORD_CHANGED',
            summary=f'User {user.username} changed their password.',
            actor=user,
            target_type='User',
            target_id=user.pk,
            request=request,
        )
        messages.success(request, 'Your password has been updated securely.')
        return redirect('core:dashboard_router')
    base_tpl = 'layouts/admin_base.html' if request.user.is_staff_portal else 'layouts/voter_base.html'
    return render(request, 'accounts/password_change.html', {'form': form, 'base_template': base_tpl})


@super_admin_required
def user_management_list(request):
    role_filter = request.GET.get('role', '').strip()
    q = request.GET.get('q', '').strip()
    users = User.objects.all().order_by('role', 'username')
    if role_filter:
        users = users.filter(role=role_filter)
    if q:
        users = users.filter(
            Q(username__icontains=q) | Q(full_name__icontains=q) | Q(email__icontains=q)
        )
    create_form = StaffUserCreateForm()
    return render(request, 'admin_panel/users_list.html', {
        'users': users,
        'role_filter': role_filter,
        'q': q,
        'roles': User.Role.choices,
        'create_form': create_form,
        'active_nav': 'settings',
    })


@super_admin_required
def user_create_view(request):
    if request.method == 'POST':
        form = StaffUserCreateForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.created_by = request.user
            user.email = form.cleaned_data['email'].strip().lower()
            user.save()
            if user.role == User.Role.VOTER:
                VoterProfile.objects.get_or_create(user=user)
            log_audit(
                action='USER_CREATED',
                summary=f'Super Admin created user {user.username} with role {user.role}.',
                actor=request.user,
                target_type='User',
                target_id=user.pk,
                metadata={'role': user.role},
                request=request,
            )
            messages.success(request, f'User "{user.display_name}" ({user.get_role_display()}) created.')
        else:
            for err in form.errors.values():
                messages.error(request, err.as_text())
    return redirect('accounts:user_management_list')


@super_admin_required
def user_edit_view(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if target_user.is_super_admin and target_user.pk != request.user.pk:
        messages.error(request, 'Cannot modify another Super Admin account.')
        return redirect('accounts:user_management_list')

    form = StaffUserRoleForm(request.POST or None, instance=target_user)
    if request.method == 'POST' and form.is_valid():
        old_role = target_user.role
        old_active = target_user.is_active
        updated = form.save(commit=False)
        # Prevent super admin from accidentally demoting or deactivating themselves
        if target_user.pk == request.user.pk:
            updated.role = User.Role.SUPER_ADMIN
            updated.is_active = True
        updated.save()
        if updated.role == User.Role.VOTER:
            VoterProfile.objects.get_or_create(user=updated)
        log_audit(
            action='USER_UPDATED',
            summary=f'Updated user {updated.username}: role {old_role}->{updated.role}, active {old_active}->{updated.is_active}.',
            actor=request.user,
            target_type='User',
            target_id=updated.pk,
            request=request,
        )
        messages.success(request, f'User "{updated.display_name}" updated.')
        return redirect('accounts:user_management_list')

    return render(request, 'admin_panel/user_edit.html', {
        'target_user': target_user,
        'form': form,
        'active_nav': 'settings',
    })
