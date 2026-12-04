from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.permissions import voter_required
from audit.services import log_audit
from candidates.models import Candidate
from elections.models import Election
from eligibility.services import EligibilityService
from notifications.models import Notification
from notifications.services import notify_admins
from voters.forms import VoterSelfProfileForm
from voters.models import VoterProfile
from voting.models import BallotParticipation
from voting.services import VotingError, VotingService


def _build_voter_election_cards(user, elections_qs):
    voted_ids = set(
        BallotParticipation.objects.filter(voter=user).values_list('election_id', flat=True)
    )
    cards = []
    for elec in elections_qs:
        elig = EligibilityService.evaluate(elec, user)
        has_voted = elec.id in voted_ids
        cards.append({
            'election': elec,
            'effective_status': elec.effective_status,
            'eligibility': elig,
            'has_voted': has_voted,
            'can_vote_now': elec.is_voting_open and elig.is_eligible and not has_voted,
            'can_view_results': elec.can_user_view_results(user),
            'candidate_count': elec.candidates.filter(approval_status=Candidate.ApprovalStatus.APPROVED).count(),
        })
    return cards


@voter_required
def voter_dashboard_view(request):
    user = request.user
    profile, _ = VoterProfile.objects.get_or_create(user=user)
    public_elections = Election.objects.exclude(
        status__in=[Election.ElectionStatus.DRAFT, Election.ElectionStatus.CANCELLED]
    ).order_by('-start_time')

    all_cards = _build_voter_election_cards(user, public_elections)
    active_cards = [c for c in all_cards if c['effective_status'] == Election.ElectionStatus.ACTIVE]
    eligible_active_cards = [c for c in active_cards if c['eligibility'].is_eligible]
    other_active_cards = [c for c in active_cards if not c['eligibility'].is_eligible]
    upcoming_cards = [
        c for c in all_cards
        if c['effective_status'] == Election.ElectionStatus.UPCOMING and c['eligibility'].is_eligible
    ]
    published_results_count = sum(1 for c in all_cards if c['can_view_results'])
    participations = BallotParticipation.objects.filter(voter=user).select_related('election')[:5]

    return render(request, 'voter_panel/dashboard.html', {
        'active_nav': 'dashboard',
        'profile': profile,
        'eligible_active_cards': eligible_active_cards,
        'other_active_cards': other_active_cards,
        'active_cards': active_cards,
        'eligible_active_count': len(eligible_active_cards),
        'upcoming_count': len(upcoming_cards),
        'published_results_count': published_results_count,
        'participations_count': BallotParticipation.objects.filter(voter=user).count(),
        'recent_participations': participations,
        'upcoming_cards': upcoming_cards[:4],
    })


@voter_required
def voter_available_elections_view(request):
    user = request.user
    show_all = request.GET.get('show', 'relevant')
    qs = Election.objects.exclude(
        status__in=[Election.ElectionStatus.DRAFT, Election.ElectionStatus.CANCELLED]
    ).order_by('-start_time')

    cards = _build_voter_election_cards(user, qs)
    # Active & paused first; optionally filter to eligible/active
    active_or_paused = [
        c for c in cards
        if c['effective_status'] in (Election.ElectionStatus.ACTIVE, Election.ElectionStatus.PAUSED)
    ]
    if show_all == 'eligible':
        active_or_paused = [c for c in active_or_paused if c['eligibility'].is_eligible]

    return render(request, 'voter_panel/available_elections.html', {
        'active_nav': 'available',
        'cards': active_or_paused,
        'show_all': show_all,
    })


@voter_required
def voter_upcoming_elections_view(request):
    user = request.user
    qs = Election.objects.exclude(
        status__in=[Election.ElectionStatus.DRAFT, Election.ElectionStatus.CANCELLED]
    ).order_by('start_time')
    cards = [c for c in _build_voter_election_cards(user, qs) if c['effective_status'] == Election.ElectionStatus.UPCOMING]
    return render(request, 'voter_panel/upcoming_elections.html', {
        'active_nav': 'upcoming',
        'cards': cards,
    })


@voter_required
def voter_election_detail_view(request, slug):
    election = get_object_or_404(
        Election.objects.exclude(status=Election.ElectionStatus.DRAFT),
        slug=slug,
    )
    elig = EligibilityService.evaluate(election, request.user)
    participation = BallotParticipation.objects.filter(election=election, voter=request.user).first()
    candidates = election.candidates.filter(
        approval_status=Candidate.ApprovalStatus.APPROVED
    ).order_by('display_order', 'full_name')

    return render(request, 'voter_panel/election_detail.html', {
        'active_nav': 'available',
        'election': election,
        'eligibility': elig,
        'participation': participation,
        'candidates': candidates,
        'can_vote_now': election.is_voting_open and elig.is_eligible and participation is None,
        'can_view_results': election.can_user_view_results(request.user),
    })


@voter_required
def voter_cast_vote_view(request, slug):
    """
    Banglish Beginner Note:
    - `slug` URL theke ase; amra `exclude(status='DRAFT')` korechi jaate voter
      kono draft election er URL guess kore vote dite na pare.
    - Vote submit (`POST`) hole sob validation backend e `VotingService.cast_vote()` kore.
    """
    election = get_object_or_404(
        Election.objects.exclude(status=Election.ElectionStatus.DRAFT),
        slug=slug,
    )
    elig = EligibilityService.evaluate(election, request.user)
    existing = BallotParticipation.objects.filter(election=election, voter=request.user).first()
    candidates = list(
        election.candidates.filter(approval_status=Candidate.ApprovalStatus.APPROVED)
        .order_by('display_order', 'full_name')
    )

    if existing:
        messages.info(request, f'You have already voted in "{election.title}". Receipt: {existing.receipt_code}')
        return redirect('voting:voter_election_detail', slug=election.slug)

    if request.method == 'POST':
        try:
            if election.voting_method == Election.VotingMethod.SINGLE_CHOICE:
                raw_cid = request.POST.get('candidate_id')
                candidate_ids = [int(raw_cid)] if (raw_cid and raw_cid.isdigit()) else []
                participation = VotingService.cast_vote(
                    election=election,
                    user=request.user,
                    candidate_ids=candidate_ids,
                    request=request,
                )
            elif election.voting_method == Election.VotingMethod.MULTIPLE_CHOICE:
                candidate_ids = [int(x) for x in request.POST.getlist('candidate_ids') if x.isdigit()]
                participation = VotingService.cast_vote(
                    election=election,
                    user=request.user,
                    candidate_ids=candidate_ids,
                    request=request,
                )
            elif election.voting_method == Election.VotingMethod.RANKED_CHOICE:
                ranked_choices = {}
                for cand in candidates:
                    val = request.POST.get(f'rank_{cand.id}', '').strip()
                    if val:
                        if not val.isdigit():
                            raise VotingError('Invalid rank value provided.')
                        ranked_choices[cand.id] = int(val)
                participation = VotingService.cast_vote(
                    election=election,
                    user=request.user,
                    ranked_choices=ranked_choices,
                    request=request,
                )
            else:
                raise VotingError('Unsupported voting method.')

            return render(request, 'voter_panel/vote_confirmation.html', {
                'active_nav': 'participation',
                'election': election,
                'participation': participation,
            })
        except VotingError as err:
            messages.error(request, str(err))

    return render(request, 'voter_panel/vote_booth.html', {
        'active_nav': 'available',
        'election': election,
        'eligibility': elig,
        'candidates': candidates,
        'rank_range': range(1, len(candidates) + 1),
        'can_vote_now': election.is_voting_open and elig.is_eligible,
    })


@voter_required
def voter_participation_view(request):
    participations = (
        BallotParticipation.objects.filter(voter=request.user)
        .select_related('election')
        .order_by('-voted_at')
    )
    return render(request, 'voter_panel/participation.html', {
        'active_nav': 'participation',
        'participations': participations,
    })


@voter_required
def voter_profile_view(request):
    profile, _ = VoterProfile.objects.get_or_create(user=request.user)
    form = VoterSelfProfileForm(request.POST or None, request.FILES or None, instance=profile)

    if request.method == 'POST' and form.is_valid():
        updated_profile = form.save(commit=False)
        user = request.user
        user.full_name = form.cleaned_data['full_name'].strip()
        if form.cleaned_data.get('profile_photo'):
            user.profile_photo = form.cleaned_data['profile_photo']
        user.save()

        submit_verify = request.POST.get('submit_verification') == '1'
        if submit_verify and updated_profile.identity_verification_status in (
            VoterProfile.VerificationStatus.UNVERIFIED,
            VoterProfile.VerificationStatus.REJECTED,
        ):
            updated_profile.identity_verification_status = VoterProfile.VerificationStatus.PENDING
            updated_profile.submitted_for_verification_at = timezone.now()
            updated_profile.rejection_reason = ''
            updated_profile.save()
            notify_admins(
                title='Identity Verification Submitted',
                message=f'{user.display_name} ({updated_profile.student_id or user.username}) submitted identity details for verification.',
                category=Notification.Category.VERIFICATION,
                link=f'/admin-panel/voters/{updated_profile.pk}/',
            )
            log_audit(
                action='VERIFICATION_SUBMITTED',
                summary=f'Voter {user.username} submitted identity information for review.',
                actor=user,
                target_type='VoterProfile',
                target_id=updated_profile.pk,
                request=request,
            )
            messages.success(request, 'Profile saved and submitted for administrator identity verification.')
        else:
            updated_profile.save()
            messages.success(request, 'Profile updated successfully.')
        return redirect('voting:voter_profile')

    return render(request, 'voter_panel/profile.html', {
        'active_nav': 'profile',
        'profile': profile,
        'form': form,
    })
