from pathlib import Path
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import User
from accounts.permissions import admin_required
from audit.services import log_audit
from notifications.models import Notification
from notifications.services import notify_user
from voters.forms import (
    AdminCreateVoterForm,
    AdminEditVoterForm,
    DepartmentForm,
    InstitutionForm,
)
from voters.models import Department, Institution, VoterProfile


@admin_required
def voter_list_view(request):
    qs = VoterProfile.objects.filter(user__role=User.Role.VOTER).select_related(
        'user', 'institution', 'department', 'verified_by'
    )

    q = request.GET.get('q', '').strip()
    dept_id = request.GET.get('department', '').strip()
    intake = request.GET.get('intake', '').strip()
    verif = request.GET.get('verification', '').strip()
    active_filter = request.GET.get('active', '').strip()

    if q:
        qs = qs.filter(
            Q(user__full_name__icontains=q)
            | Q(user__username__icontains=q)
            | Q(user__email__icontains=q)
            | Q(student_id__icontains=q)
        )
    if dept_id.isdigit():
        qs = qs.filter(department_id=int(dept_id))
    if intake:
        qs = qs.filter(intake__iexact=intake)
    if verif:
        qs = qs.filter(identity_verification_status=verif)
    if active_filter == '1':
        qs = qs.filter(user__is_active=True)
    elif active_filter == '0':
        qs = qs.filter(user__is_active=False)

    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_panel/voters_list.html', {
        'active_nav': 'voters',
        'page_obj': page_obj,
        'departments': Department.objects.select_related('institution').all(),
        'verif_choices': VoterProfile.VerificationStatus.choices,
        'q': q,
        'dept_id': dept_id,
        'intake': intake,
        'verif': verif,
        'active_filter': active_filter,
        'pending_count': VoterProfile.objects.filter(
            user__role=User.Role.VOTER,
            identity_verification_status=VoterProfile.VerificationStatus.PENDING,
        ).count(),
    })


@admin_required
def voter_create_view(request):
    form = AdminCreateVoterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        cd = form.cleaned_data
        user = User.objects.create_user(
            username=cd['username'],
            email=cd['email'],
            password=cd['password'],
            full_name=cd['full_name'],
            role=User.Role.VOTER,
            is_email_verified=cd['is_email_verified'],
            created_by=request.user,
        )
        verif_status = cd['identity_verification_status']
        profile = VoterProfile.objects.create(
            user=user,
            institution=cd.get('institution'),
            department=cd.get('department'),
            student_id=(cd.get('student_id') or '').strip(),
            intake=(cd.get('intake') or '').strip(),
            membership_status=cd['membership_status'],
            identity_verification_status=verif_status,
            verified_by=request.user if verif_status == VoterProfile.VerificationStatus.VERIFIED else None,
            verified_at=timezone.now() if verif_status == VoterProfile.VerificationStatus.VERIFIED else None,
        )
        notify_user(
            recipient=user,
            title='Voter Account Created by Administrator',
            message='Your VoteDin voter account has been provisioned. Please change your password after signing in.',
            category=Notification.Category.SYSTEM,
            link='/voter/profile/',
        )
        log_audit(
            action='VOTER_ADMIN_CREATED',
            summary=f'Admin created voter {user.username} (verification={verif_status}).',
            actor=request.user,
            target_type='VoterProfile',
            target_id=profile.pk,
            request=request,
        )
        messages.success(request, f'Voter "{user.display_name}" registered successfully.')
        return redirect('voters:voter_detail', pk=profile.pk)

    return render(request, 'admin_panel/voter_create.html', {
        'active_nav': 'voters',
        'form': form,
    })


@admin_required
def voter_detail_view(request, pk):
    profile = get_object_or_404(
        VoterProfile.objects.select_related('user', 'institution', 'department', 'verified_by'),
        pk=pk,
    )
    form = AdminEditVoterForm(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        updated_profile = form.save(commit=False)
        user = profile.user
        user.full_name = form.cleaned_data['full_name']
        user.email = form.cleaned_data['email'].strip().lower()
        user.is_active = form.cleaned_data['is_active']
        user.is_email_verified = form.cleaned_data['is_email_verified']
        user.save()
        if updated_profile.identity_verification_status == VoterProfile.VerificationStatus.VERIFIED and not updated_profile.verified_at:
            updated_profile.verified_by = request.user
            updated_profile.verified_at = timezone.now()
        updated_profile.save()
        log_audit(
            action='VOTER_UPDATED',
            summary=f'Updated voter profile for {user.username} (active={user.is_active}, verif={updated_profile.identity_verification_status}).',
            actor=request.user,
            target_type='VoterProfile',
            target_id=profile.pk,
            request=request,
        )
        messages.success(request, f'Voter "{user.display_name}" updated.')
        return redirect('voters:voter_detail', pk=profile.pk)

    participation_count = profile.user.ballot_participations.count()
    return render(request, 'admin_panel/voter_detail.html', {
        'active_nav': 'voters',
        'profile': profile,
        'form': form,
        'participation_count': participation_count,
    })


@admin_required
def voter_verify_action_view(request, pk):
    profile = get_object_or_404(VoterProfile.objects.select_related('user'), pk=pk)
    if request.method == 'POST':
        decision = request.POST.get('decision', '').strip()
        if decision == 'approve':
            profile.identity_verification_status = VoterProfile.VerificationStatus.VERIFIED
            profile.verified_by = request.user
            profile.verified_at = timezone.now()
            profile.rejection_reason = ''
            profile.save()
            notify_user(
                recipient=profile.user,
                title='Identity Verification Approved',
                message='Your voter identity has been verified. You can now participate in elections for which you are eligible.',
                category=Notification.Category.VERIFICATION,
                link='/voter/elections/',
            )
            log_audit(
                action='VOTER_VERIFICATION_APPROVED',
                summary=f'Approved identity verification for voter {profile.user.username}.',
                actor=request.user,
                target_type='VoterProfile',
                target_id=profile.pk,
                request=request,
            )
            messages.success(request, f'Approved verification for "{profile.user.display_name}".')
        elif decision == 'reject':
            reason = request.POST.get('rejection_reason', '').strip() or 'Submitted details could not be verified.'
            profile.identity_verification_status = VoterProfile.VerificationStatus.REJECTED
            profile.rejection_reason = reason
            profile.verified_by = request.user
            profile.verified_at = timezone.now()
            profile.save()
            notify_user(
                recipient=profile.user,
                title='Identity Verification Rejected',
                message=f'Your identity verification was not approved. Reason: {reason}. You may update your details and resubmit.',
                category=Notification.Category.VERIFICATION,
                link='/voter/profile/',
            )
            log_audit(
                action='VOTER_VERIFICATION_REJECTED',
                summary=f'Rejected identity verification for voter {profile.user.username}: {reason}',
                actor=request.user,
                target_type='VoterProfile',
                target_id=profile.pk,
                request=request,
            )
            messages.warning(request, f'Rejected verification for "{profile.user.display_name}".')
        elif decision == 'toggle_active':
            user = profile.user
            user.is_active = not user.is_active
            user.save(update_fields=['is_active'])
            state = 'activated' if user.is_active else 'deactivated'
            log_audit(
                action='VOTER_ACCOUNT_STATUS_CHANGED',
                summary=f'Voter account {user.username} {state}.',
                actor=request.user,
                target_type='User',
                target_id=user.pk,
                request=request,
            )
            messages.info(request, f'Account "{user.display_name}" {state}.')
    next_url = request.POST.get('next', '')
    if next_url == 'list':
        return redirect('voters:voter_list')
    return redirect('voters:voter_detail', pk=profile.pk)


@login_required
def verification_document_view(request, pk):
    """
    Serves a voter's verification document strictly to Admins/Super Admins
    or the voter who owns the profile.

    Banglish Beginner Note:
    - `VoterProfile.objects.get(pk=pk)` use korle record na thakle 500 Server Error hoy;
      `get_object_or_404` use korle clean 404 Not Found page dekhay.
    """
    profile = get_object_or_404(VoterProfile.objects.select_related('user'), pk=pk)
    if not (request.user.is_admin_role or request.user.pk == profile.user_id):
        raise PermissionDenied('You do not have permission to access this verification document.')
    if not profile.verification_document:
        raise Http404('No verification document uploaded.')
    file_path = Path(profile.verification_document.path)
    if not file_path.exists():
        raise Http404('Verification document file is missing on disk.')
    return FileResponse(open(file_path, 'rb'), as_attachment=False, filename=file_path.name)


@admin_required
def voter_delete_view(request, pk):
    profile = get_object_or_404(VoterProfile.objects.select_related('user'), pk=pk)
    if request.method == 'POST':
        user = profile.user
        name = user.display_name
        user.delete()
        log_audit(
            action='VOTER_DELETED',
            summary=f'Deleted voter account "{name}" (profile #{pk}).',
            actor=request.user,
            target_type='VoterProfile',
            target_id=pk,
            request=request,
        )
        messages.success(request, f'Voter "{name}" deleted.')
        return redirect('voters:voter_list')
    return redirect('voters:voter_detail', pk=pk)


@admin_required
def institution_delete_view(request, pk):
    inst = get_object_or_404(Institution, pk=pk)
    if request.method == 'POST':
        name = inst.name
        inst.delete()
        log_audit(
            action='INSTITUTION_DELETED',
            summary=f'Deleted institution "{name}".',
            actor=request.user,
            target_type='Institution',
            target_id=pk,
            request=request,
        )
        messages.success(request, f'Institution "{name}" deleted.')
    return redirect('voters:institutions_departments')


@admin_required
def department_delete_view(request, pk):
    dept = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        code = dept.code
        dept.delete()
        log_audit(
            action='DEPARTMENT_DELETED',
            summary=f'Deleted department "{code}".',
            actor=request.user,
            target_type='Department',
            target_id=pk,
            request=request,
        )
        messages.success(request, f'Department "{code}" deleted.')
    return redirect('voters:institutions_departments')


@admin_required
def institutions_departments_view(request):
    inst_form = InstitutionForm()
    dept_form = DepartmentForm()

    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        if form_type == 'institution':
            inst_form = InstitutionForm(request.POST)
            if inst_form.is_valid():
                inst = inst_form.save()
                log_audit(
                    action='INSTITUTION_CREATED',
                    summary=f'Created institution "{inst.name}" ({inst.code}).',
                    actor=request.user,
                    target_type='Institution',
                    target_id=inst.pk,
                    request=request,
                )
                messages.success(request, f'Institution "{inst.name}" added.')
                return redirect('voters:institutions_departments')
        elif form_type == 'department':
            dept_form = DepartmentForm(request.POST)
            if dept_form.is_valid():
                dept = dept_form.save()
                log_audit(
                    action='DEPARTMENT_CREATED',
                    summary=f'Created department "{dept.code}" under {dept.institution.code}.',
                    actor=request.user,
                    target_type='Department',
                    target_id=dept.pk,
                    request=request,
                )
                messages.success(request, f'Department "{dept.code}" added.')
                return redirect('voters:institutions_departments')

    return render(request, 'admin_panel/institutions_departments.html', {
        'active_nav': 'voters',
        'institutions': Institution.objects.prefetch_related('departments').all(),
        'inst_form': inst_form,
        'dept_form': dept_form,
    })
