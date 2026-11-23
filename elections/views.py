import json
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import User
from accounts.permissions import (
    admin_required,
    can_manage_election,
    can_observe_election,
    get_accessible_elections_for_staff,
    staff_portal_required,
)
from audit.services import log_audit
from candidates.models import Candidate
from elections.forms import AssignRoleElectionForm, ElectionForm
from elections.models import Election, ElectionJudge, ElectionManager
from eligibility.models import EligibilityRule
from eligibility.services import EligibilityService
from notifications.models import Notification
from notifications.services import notify_user
from voters.models import VoterProfile
from voting.models import AnonymousVote, BallotParticipation


@staff_portal_required
def admin_overview_view(request):
    user = request.user
    elections_qs = get_accessible_elections_for_staff(user)
    all_elections = list(elections_qs)

    total_elections = len(all_elections)
    active_elections = sum(1 for e in all_elections if e.effective_status == Election.ElectionStatus.ACTIVE)
    upcoming_elections = sum(1 for e in all_elections if e.effective_status == Election.ElectionStatus.UPCOMING)
    completed_elections = sum(1 for e in all_elections if e.effective_status == Election.ElectionStatus.COMPLETED)

    total_voters = User.objects.filter(role=User.Role.VOTER).count()
    verified_voters = VoterProfile.objects.filter(
        user__role=User.Role.VOTER,
        identity_verification_status=VoterProfile.VerificationStatus.VERIFIED,
    ).count()
    pending_verifications = VoterProfile.objects.filter(
        user__role=User.Role.VOTER,
        identity_verification_status=VoterProfile.VerificationStatus.PENDING,
    ).select_related('user', 'department', 'institution')[:6]
    pending_verifications_count = VoterProfile.objects.filter(
        user__role=User.Role.VOTER,
        identity_verification_status=VoterProfile.VerificationStatus.PENDING,
    ).count()

    total_votes = AnonymousVote.objects.filter(election__in=elections_qs).count()
    recent_elections = (
        elections_qs.annotate(
            ballot_count=Count('anonymous_votes', distinct=True),
            candidate_count=Count('candidates', distinct=True),
        )
        .order_by('-created_at')[:6]
    )

    # Chart data: turnout per recent election (up to 6)
    chart_labels = []
    chart_votes = []
    chart_eligible = []
    for elec in list(recent_elections)[:6]:
        chart_labels.append(elec.title[:26] + ('…' if len(elec.title) > 26 else ''))
        chart_votes.append(elec.ballot_count)
        chart_eligible.append(EligibilityService.count_eligible_voters(elec))

    return render(request, 'admin_panel/overview.html', {
        'active_nav': 'overview',
        'total_elections': total_elections,
        'active_elections': active_elections,
        'upcoming_elections': upcoming_elections,
        'completed_elections': completed_elections,
        'total_voters': total_voters,
        'verified_voters': verified_voters,
        'pending_verifications': pending_verifications,
        'pending_verifications_count': pending_verifications_count,
        'total_votes': total_votes,
        'recent_elections': recent_elections,
        'chart_labels_json': json.dumps(chart_labels),
        'chart_votes_json': json.dumps(chart_votes),
        'chart_eligible_json': json.dumps(chart_eligible),
    })


@staff_portal_required
def election_list_view(request):
    qs = get_accessible_elections_for_staff(request.user).annotate(
        candidate_count=Count('candidates', distinct=True),
        ballot_count=Count('anonymous_votes', distinct=True),
    )

    q = request.GET.get('q', '').strip()
    etype = request.GET.get('type', '').strip()
    status_filter = request.GET.get('status', '').strip()
    sort = request.GET.get('sort', '-start_time')

    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(slug__icontains=q))
    if etype:
        qs = qs.filter(election_type=etype)
    if status_filter:
        qs = qs.filter(status=status_filter)

    allowed_sorts = {'start_time', '-start_time', 'title', '-title', '-created_at', 'status'}
    if sort in allowed_sorts:
        qs = qs.order_by(sort)

    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_panel/elections_list.html', {
        'active_nav': 'elections',
        'page_obj': page_obj,
        'q': q,
        'etype': etype,
        'status_filter': status_filter,
        'sort': sort,
        'election_types': Election.ElectionType.choices,
        'election_statuses': Election.ElectionStatus.choices,
    })


@admin_required
def election_create_view(request):
    form = ElectionForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        election = form.save(commit=False)
        election.created_by = request.user
        election.save()
        # Automatically initialize default EligibilityRule for the election
        EligibilityRule.objects.create(
            election=election,
            require_active_account=True,
            require_verified_identity=election.require_verified_identity,
        )
        log_audit(
            action='ELECTION_CREATED',
            summary=f'Created election "{election.title}" ({election.get_election_type_display()}).',
            actor=request.user,
            target_type='Election',
            target_id=election.pk,
            metadata={'voting_method': election.voting_method, 'status': election.status},
            request=request,
        )
        messages.success(request, f'Election "{election.title}" created. You can now add candidates and configure eligibility.')
        return redirect('elections:election_detail', pk=election.pk)

    return render(request, 'admin_panel/election_form.html', {
        'active_nav': 'elections',
        'form': form,
        'is_edit': False,
    })


@staff_portal_required
def election_detail_view(request, pk):
    election = get_object_or_404(Election, pk=pk)
    if not can_observe_election(request.user, election):
        raise PermissionDenied('You are not authorized to view this election.')

    candidates = election.candidates.all().order_by('display_order', 'full_name')
    managers = election.manager_assignments.select_related('user')
    judges = election.judge_assignments.select_related('user')
    rule, _ = EligibilityRule.objects.get_or_create(election=election)
    eligible_count = EligibilityService.count_eligible_voters(election)
    ballot_count = AnonymousVote.objects.filter(election=election).count()
    turnout = round((ballot_count / eligible_count) * 100, 2) if eligible_count > 0 else 0.0

    return render(request, 'admin_panel/election_detail.html', {
        'active_nav': 'elections',
        'election': election,
        'candidates': candidates,
        'managers': managers,
        'judges': judges,
        'rule': rule,
        'eligible_count': eligible_count,
        'ballot_count': ballot_count,
        'turnout': turnout,
        'can_manage': can_manage_election(request.user, election),
    })


@staff_portal_required
def election_edit_view(request, pk):
    election = get_object_or_404(Election, pk=pk)
    if not can_manage_election(request.user, election):
        raise PermissionDenied('You do not have permission to edit this election.')

    form = ElectionForm(request.POST or None, request.FILES or None, instance=election)
    if request.method == 'POST' and form.is_valid():
        updated = form.save()
        log_audit(
            action='ELECTION_UPDATED',
            summary=f'Updated election "{updated.title}" (status={updated.status}).',
            actor=request.user,
            target_type='Election',
            target_id=updated.pk,
            request=request,
        )
        messages.success(request, f'Election "{updated.title}" updated successfully.')
        return redirect('elections:election_detail', pk=updated.pk)

    return render(request, 'admin_panel/election_form.html', {
        'active_nav': 'elections',
        'form': form,
        'election': election,
        'is_edit': True,
    })


@admin_required
def election_delete_view(request, pk):
    election = get_object_or_404(Election, pk=pk)
    if request.method == 'POST':
        if election.has_ballots:
            messages.error(request, 'Cannot delete an election that already has cast ballots. Cancel or archive it instead.')
            return redirect('elections:election_detail', pk=election.pk)
        title = election.title
        election.delete()
        log_audit(
            action='ELECTION_DELETED',
            summary=f'Deleted election "{title}".',
            actor=request.user,
            target_type='Election',
            target_id=pk,
            request=request,
        )
        messages.success(request, f'Election "{title}" deleted.')
        return redirect('elections:election_list')
    return redirect('elections:election_detail', pk=pk)


@staff_portal_required
def election_status_action_view(request, pk):
    election = get_object_or_404(Election, pk=pk)
    if not can_manage_election(request.user, election):
        raise PermissionDenied('You cannot modify this election status.')
    if request.method != 'POST':
        return redirect('elections:election_detail', pk=pk)

    action = request.POST.get('action', '').strip()
    old_status = election.status

    if action == 'publish':
        if election.candidates.filter(approval_status=Candidate.ApprovalStatus.APPROVED).count() < 1:
            messages.error(request, 'Add at least one approved candidate before publishing.')
            return redirect('elections:election_detail', pk=pk)
        now = timezone.now()
        election.status = Election.ElectionStatus.ACTIVE if election.start_time <= now <= election.end_time else Election.ElectionStatus.PUBLISHED
        election.save(update_fields=['status', 'updated_at'])
        msg = f'Election "{election.title}" published.'
    elif action == 'pause':
        election.status = Election.ElectionStatus.PAUSED
        election.save(update_fields=['status', 'updated_at'])
        msg = f'Election "{election.title}" paused.'
    elif action == 'resume':
        if old_status == Election.ElectionStatus.COMPLETED:
            messages.error(request, 'Completed elections cannot be resumed without the authorized Reopen workflow.')
            return redirect('elections:election_detail', pk=pk)
        election.status = Election.ElectionStatus.ACTIVE
        election.save(update_fields=['status', 'updated_at'])
        msg = f'Election "{election.title}" resumed.'
    elif action == 'complete':
        election.status = Election.ElectionStatus.COMPLETED
        election.save(update_fields=['status', 'updated_at'])
        msg = f'Election "{election.title}" marked as Completed.'
    elif action == 'cancel':
        if not request.user.is_admin_role:
            raise PermissionDenied('Only Administrators may cancel an election.')
        election.status = Election.ElectionStatus.CANCELLED
        election.save(update_fields=['status', 'updated_at'])
        msg = f'Election "{election.title}" cancelled.'
    elif action == 'reopen':
        if not request.user.is_admin_role:
            raise PermissionDenied('Only Administrators may reopen a completed election.')
        reason = request.POST.get('reopen_reason', '').strip()
        if len(reason) < 10:
            messages.error(request, 'A detailed justification (at least 10 characters) is required to reopen a completed election.')
            return redirect('elections:election_detail', pk=pk)
        election.status = Election.ElectionStatus.ACTIVE
        election.reopened_reason = reason
        election.reopened_by = request.user
        election.reopened_at = timezone.now()
        election.save(update_fields=['status', 'reopened_reason', 'reopened_by', 'reopened_at', 'updated_at'])
        msg = f'Election "{election.title}" formally reopened. Audit recorded.'
    elif action == 'publish_results':
        if not request.user.is_admin_role:
            raise PermissionDenied('Only Administrators may publish official results.')
        election.results_published = True
        election.results_published_at = timezone.now()
        election.save(update_fields=['results_published', 'results_published_at', 'updated_at'])
        msg = f'Official results published for "{election.title}".'
    elif action == 'unpublish_results':
        if not request.user.is_admin_role:
            raise PermissionDenied('Only Administrators may unpublish results.')
        election.results_published = False
        election.save(update_fields=['results_published', 'updated_at'])
        msg = f'Results hidden for "{election.title}".'
    else:
        messages.error(request, 'Invalid election action.')
        return redirect('elections:election_detail', pk=pk)

    log_audit(
        action=f'ELECTION_{action.upper()}',
        summary=f'{msg} (status: {old_status} -> {election.status})',
        actor=request.user,
        target_type='Election',
        target_id=election.pk,
        metadata={'old_status': old_status, 'new_status': election.status, 'reason': election.reopened_reason if action == 'reopen' else ''},
        request=request,
    )
    messages.success(request, msg)
    return redirect('elections:election_detail', pk=pk)


@admin_required
def managers_list_view(request):
    assignments = ElectionManager.objects.select_related('election', 'user', 'assigned_by')
    form = AssignRoleElectionForm(User.Role.MANAGER, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        election = form.cleaned_data['election']
        manager_user = form.cleaned_data['user']
        obj, created = ElectionManager.objects.get_or_create(
            election=election,
            user=manager_user,
            defaults={'assigned_by': request.user},
        )
        if created:
            notify_user(
                recipient=manager_user,
                title=f'Assigned as Election Manager: {election.title}',
                message=f'You have been assigned to manage the election "{election.title}".',
                category=Notification.Category.ELECTION,
                link=f'/admin-panel/elections/{election.pk}/',
            )
            log_audit(
                action='MANAGER_ASSIGNED',
                summary=f'Assigned manager {manager_user.username} to "{election.title}".',
                actor=request.user,
                target_type='ElectionManager',
                target_id=obj.pk,
                request=request,
            )
            messages.success(request, f'{manager_user.display_name} assigned as Manager for "{election.title}".')
        else:
            messages.info(request, 'This manager is already assigned to that election.')
        return redirect('elections:managers_list')

    return render(request, 'admin_panel/managers_list.html', {
        'active_nav': 'managers',
        'assignments': assignments,
        'form': form,
    })


@admin_required
def remove_manager_view(request, pk):
    assignment = get_object_or_404(ElectionManager, pk=pk)
    if request.method == 'POST':
        summary = f'Removed manager {assignment.user.username} from "{assignment.election.title}".'
        assignment.delete()
        log_audit(action='MANAGER_REMOVED', summary=summary, actor=request.user, target_type='ElectionManager', target_id=pk, request=request)
        messages.success(request, summary)
    return redirect('elections:managers_list')


@admin_required
def judges_list_view(request):
    assignments = ElectionJudge.objects.select_related('election', 'user', 'assigned_by')
    form = AssignRoleElectionForm(User.Role.JUDGE, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        election = form.cleaned_data['election']
        judge_user = form.cleaned_data['user']
        obj, created = ElectionJudge.objects.get_or_create(
            election=election,
            user=judge_user,
            defaults={'assigned_by': request.user},
        )
        if created:
            notify_user(
                recipient=judge_user,
                title=f'Assigned as Judge / Observer: {election.title}',
                message=f'You have been assigned to observe the election "{election.title}".',
                category=Notification.Category.ELECTION,
                link=f'/admin-panel/elections/{election.pk}/',
            )
            log_audit(
                action='JUDGE_ASSIGNED',
                summary=f'Assigned judge {judge_user.username} to "{election.title}".',
                actor=request.user,
                target_type='ElectionJudge',
                target_id=obj.pk,
                request=request,
            )
            messages.success(request, f'{judge_user.display_name} assigned as Judge for "{election.title}".')
        else:
            messages.info(request, 'This judge is already assigned to that election.')
        return redirect('elections:judges_list')

    return render(request, 'admin_panel/judges_list.html', {
        'active_nav': 'judges',
        'assignments': assignments,
        'form': form,
    })


@admin_required
def remove_judge_view(request, pk):
    assignment = get_object_or_404(ElectionJudge, pk=pk)
    if request.method == 'POST':
        summary = f'Removed judge {assignment.user.username} from "{assignment.election.title}".'
        assignment.delete()
        log_audit(action='JUDGE_REMOVED', summary=summary, actor=request.user, target_type='ElectionJudge', target_id=pk, request=request)
        messages.success(request, summary)
    return redirect('elections:judges_list')
