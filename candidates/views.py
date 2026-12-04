from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import (
    can_manage_election,
    get_accessible_elections_for_staff,
    staff_portal_required,
)
from audit.services import log_audit
from candidates.forms import CandidateForm
from candidates.models import Candidate
from elections.models import Election


def _manageable_elections(user):
    if user.is_admin_role:
        return Election.objects.all()
    if user.is_manager_role:
        return Election.objects.filter(manager_assignments__user=user).distinct()
    return Election.objects.none()


@staff_portal_required
def candidate_list_view(request):
    accessible_elections = get_accessible_elections_for_staff(request.user)
    qs = Candidate.objects.filter(election__in=accessible_elections).select_related('election')

    q = request.GET.get('q', '').strip()
    election_id = request.GET.get('election', '').strip()
    status_filter = request.GET.get('status', '').strip()

    if q:
        qs = qs.filter(
            Q(full_name__icontains=q) | Q(symbol__icontains=q) | Q(affiliation__icontains=q)
        )
    if election_id.isdigit():
        qs = qs.filter(election_id=int(election_id))
    if status_filter:
        qs = qs.filter(approval_status=status_filter)

    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_panel/candidates_list.html', {
        'active_nav': 'candidates',
        'page_obj': page_obj,
        'elections': accessible_elections,
        'q': q,
        'election_id': election_id,
        'status_filter': status_filter,
        'statuses': Candidate.ApprovalStatus.choices,
        'can_create': request.user.is_admin_role or request.user.is_manager_role,
    })


@staff_portal_required
def candidate_create_view(request):
    manageable = _manageable_elections(request.user)
    if not manageable.exists() and not request.user.is_admin_role:
        raise PermissionDenied('You do not have permission to add candidates.')

    initial = {}
    pre_election = request.GET.get('election')
    if pre_election and pre_election.isdigit():
        initial['election'] = int(pre_election)

    form = CandidateForm(manageable, request.POST or None, request.FILES or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        candidate = form.save(commit=False)
        if not can_manage_election(request.user, candidate.election):
            raise PermissionDenied('You cannot add candidates to this election.')
        if candidate.election.has_started or candidate.election.has_ballots:
            messages.error(request, 'Cannot add candidates after voting has started or ballots have been cast.')
            return redirect('elections:election_detail', pk=candidate.election_id)
        candidate.created_by = request.user
        candidate.save()
        log_audit(
            action='CANDIDATE_CREATED',
            summary=f'Added candidate "{candidate.full_name}" ({candidate.symbol}) to "{candidate.election.title}".',
            actor=request.user,
            target_type='Candidate',
            target_id=candidate.pk,
            request=request,
        )
        messages.success(request, f'Candidate "{candidate.full_name}" added successfully.')
        return redirect('elections:election_detail', pk=candidate.election_id)

    return render(request, 'admin_panel/candidate_form.html', {
        'active_nav': 'candidates',
        'form': form,
        'is_edit': False,
    })


@staff_portal_required
def candidate_edit_view(request, pk):
    candidate = get_object_or_404(Candidate.objects.select_related('election'), pk=pk)
    if not can_manage_election(request.user, candidate.election):
        raise PermissionDenied('You do not have permission to edit this candidate.')
    if candidate.election.has_started or candidate.election.has_ballots:
        messages.error(request, 'Candidates are locked after voting has started or ballots have been cast.')
        return redirect('elections:election_detail', pk=candidate.election_id)

    manageable = _manageable_elections(request.user)
    form = CandidateForm(manageable, request.POST or None, request.FILES or None, instance=candidate)
    if request.method == 'POST' and form.is_valid():
        updated = form.save()
        log_audit(
            action='CANDIDATE_UPDATED',
            summary=f'Updated candidate "{updated.full_name}" in "{updated.election.title}".',
            actor=request.user,
            target_type='Candidate',
            target_id=updated.pk,
            request=request,
        )
        messages.success(request, f'Candidate "{updated.full_name}" updated.')
        return redirect('elections:election_detail', pk=updated.election_id)

    return render(request, 'admin_panel/candidate_form.html', {
        'active_nav': 'candidates',
        'form': form,
        'candidate': candidate,
        'is_edit': True,
    })


@staff_portal_required
def candidate_delete_view(request, pk):
    candidate = get_object_or_404(Candidate.objects.select_related('election'), pk=pk)
    if not can_manage_election(request.user, candidate.election):
        raise PermissionDenied('You do not have permission to delete this candidate.')

    if request.method == 'POST':
        election = candidate.election
        if election.has_started or election.has_ballots:
            messages.error(
                request,
                'Cannot delete a candidate after voting has begun or ballots have been cast.',
            )
            return redirect('elections:election_detail', pk=election.pk)
        name = candidate.full_name
        candidate.delete()
        log_audit(
            action='CANDIDATE_DELETED',
            summary=f'Deleted candidate "{name}" from "{election.title}".',
            actor=request.user,
            target_type='Candidate',
            target_id=pk,
            request=request,
        )
        messages.success(request, f'Candidate "{name}" removed.')
        return redirect('elections:election_detail', pk=election.pk)
    return redirect('candidates:candidate_list')
