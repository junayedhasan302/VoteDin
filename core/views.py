from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.permissions import get_accessible_elections_for_staff
from candidates.models import Candidate
from elections.models import Election
from voters.models import VoterProfile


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


def set_theme_view(request):
    theme = request.POST.get('theme') or request.GET.get('theme') or 'dark'
    if theme not in ('light', 'dark'):
        theme = 'dark'
    request.session['ui_theme'] = theme
    if request.user.is_authenticated:
        request.user.preferred_theme = theme
        request.user.save(update_fields=['preferred_theme'])
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'theme': theme})
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or '/'
    return redirect(next_url)


def set_language_view(request):
    lang = request.POST.get('lang') or request.GET.get('lang') or 'en'
    if lang not in ('en', 'bn'):
        lang = 'en'
    request.session['ui_lang'] = lang
    if request.user.is_authenticated:
        request.user.preferred_language = lang
        request.user.save(update_fields=['preferred_language'])
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'lang': lang})
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or '/'
    return redirect(next_url)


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
