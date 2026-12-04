from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.models import User
from accounts.permissions import get_accessible_elections_for_staff
from candidates.models import Candidate
from elections.models import Election
from eligibility.services import EligibilityService
from voters.models import VoterProfile
from voting.models import AnonymousVote, BallotParticipation


def home_view(request):
    if request.user.is_authenticated:
        return redirect('core:dashboard_router')
    return redirect('accounts:login')


@login_required
def dashboard_router(request):
    if request.user.is_staff_portal:
        return redirect('elections:admin_overview')
    return redirect('voting:voter_dashboard')


def health_check_view(request):
    return JsonResponse({
        'status': 'ok',
        'app': 'VoteDin',
        'timestamp': timezone.now().isoformat(),
    })


def _safe_redirect_target(request, fallback='/'):
    candidate = request.POST.get('next') or request.META.get('HTTP_REFERER') or ''
    if candidate and url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return fallback


@require_POST
def set_theme_view(request):
    theme = request.POST.get('theme', 'dark')
    if theme not in ('light', 'dark'):
        theme = 'dark'
    request.session['ui_theme'] = theme
    if request.user.is_authenticated:
        request.user.preferred_theme = theme
        request.user.save(update_fields=['preferred_theme'])
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'theme': theme})
    return redirect(_safe_redirect_target(request))


@require_POST
def set_language_view(request):
    lang = request.POST.get('lang', 'en')
    if lang not in ('en', 'bn'):
        lang = 'en'
    request.session['ui_lang'] = lang
    if request.user.is_authenticated:
        request.user.preferred_language = lang
        request.user.save(update_fields=['preferred_language'])
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'lang': lang})
    return redirect(_safe_redirect_target(request))


@login_required
def live_summary_view(request):
    """
    Lightweight polling endpoint for live UI updates (30s interval).
    Strictly role-scoped and NEVER exposes unpublished tallies or voter identities.
    """
    user = request.user
    unread = user.notifications.filter(is_read=False).count()

    if user.is_staff_portal:
        elections_qs = get_accessible_elections_for_staff(user)
        all_elecs = list(elections_qs)
        payload = {
            'role_scope': 'staff',
            'unread_notifications': unread,
            'total_elections': len(all_elecs),
            'draft_elections': sum(1 for e in all_elecs if e.effective_status == Election.ElectionStatus.DRAFT),
            'active_elections': sum(1 for e in all_elecs if e.effective_status == Election.ElectionStatus.ACTIVE),
            'completed_elections': sum(1 for e in all_elecs if e.effective_status == Election.ElectionStatus.COMPLETED),
            'total_candidates': Candidate.objects.filter(election__in=elections_qs).count(),
            'votes_cast': AnonymousVote.objects.filter(election__in=elections_qs).count(),
            'timestamp': timezone.now().isoformat(),
        }
        if user.is_admin_role:
            payload['registered_voters'] = User.objects.filter(role=User.Role.VOTER).count()
            payload['approved_voters'] = VoterProfile.objects.filter(
                user__role=User.Role.VOTER,
                identity_verification_status=VoterProfile.VerificationStatus.VERIFIED,
            ).count()
            payload['pending_approvals'] = VoterProfile.objects.filter(
                user__role=User.Role.VOTER,
                identity_verification_status=VoterProfile.VerificationStatus.PENDING,
            ).count()
        return JsonResponse(payload)

    # Voter scope: only own verification status, eligible open election count, and published results count
    profile = VoterProfile.objects.filter(user=user).first()
    public_elecs = Election.objects.exclude(
        status__in=[Election.ElectionStatus.DRAFT, Election.ElectionStatus.CANCELLED]
    )
    voted_ids = set(BallotParticipation.objects.filter(voter=user).values_list('election_id', flat=True))
    eligible_open = 0
    published_results = 0
    for elec in public_elecs:
        if elec.is_voting_open and elec.id not in voted_ids and EligibilityService.evaluate(elec, user).is_eligible:
            eligible_open += 1
        if elec.can_user_view_results(user):
            published_results += 1

    return JsonResponse({
        'role_scope': 'voter',
        'unread_notifications': unread,
        'verification_status': profile.get_identity_verification_status_display() if profile else 'Registered',
        'eligible_open_elections': eligible_open,
        'published_results_count': published_results,
        'participations_count': len(voted_ids),
        'timestamp': timezone.now().isoformat(),
    })


@login_required
def global_search_view(request):
    q = request.GET.get('q', '').strip()
    user = request.user
    elections_res = []
    candidates_res = []
    voters_res = []

    if q:
        if user.is_staff_portal:
            accessible = get_accessible_elections_for_staff(user)
            elections_res = accessible.filter(
                Q(title__icontains=q) | Q(description__icontains=q) | Q(slug__icontains=q)
            )[:15]
            candidates_res = Candidate.objects.filter(election__in=accessible).filter(
                Q(full_name__icontains=q) | Q(symbol__icontains=q) | Q(affiliation__icontains=q)
            ).select_related('election')[:15]
            if user.is_admin_role:
                voters_res = VoterProfile.objects.select_related('user', 'department', 'institution').filter(
                    Q(user__full_name__icontains=q)
                    | Q(user__username__icontains=q)
                    | Q(user__email__icontains=q)
                    | Q(student_id__icontains=q)
                    | Q(intake__icontains=q)
                )[:15]
        else:
            elections_res = Election.objects.exclude(
                status__in=[Election.ElectionStatus.DRAFT, Election.ElectionStatus.CANCELLED]
            ).filter(Q(title__icontains=q) | Q(description__icontains=q))[:15]
            candidates_res = Candidate.objects.filter(
                election__in=elections_res,
                approval_status=Candidate.ApprovalStatus.APPROVED,
            ).filter(
                Q(full_name__icontains=q) | Q(symbol__icontains=q) | Q(affiliation__icontains=q)
            ).select_related('election')[:15]

    base_tpl = 'layouts/admin_base.html' if user.is_staff_portal else 'layouts/voter_base.html'
    return render(request, 'core/search_results.html', {
        'q': q,
        'elections_res': elections_res,
        'candidates_res': candidates_res,
        'voters_res': voters_res,
        'base_template': base_tpl,
    })
