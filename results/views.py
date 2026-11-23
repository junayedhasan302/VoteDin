import json
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from accounts.permissions import (
    can_observe_election,
    get_accessible_elections_for_staff,
    staff_portal_required,
    voter_required,
)
from audit.services import log_audit
from elections.models import Election
from results.services import ResultService


@staff_portal_required
def admin_results_overview_view(request):
    elections = get_accessible_elections_for_staff(request.user)
    summaries = [ResultService.calculate_election_results(e) for e in elections]
    return render(request, 'admin_panel/results_overview.html', {
        'active_nav': 'results',
        'summaries': summaries,
    })


@staff_portal_required
def admin_reports_view(request):
    elections = get_accessible_elections_for_staff(request.user)
    summaries = [ResultService.calculate_election_results(e) for e in elections]
    return render(request, 'admin_panel/reports.html', {
        'active_nav': 'reports',
        'summaries': summaries,
    })


@login_required
def election_results_detail_view(request, slug):
    election = get_object_or_404(Election, slug=slug)
    user = request.user
    if not election.can_user_view_results(user):
        raise PermissionDenied('Results for this election are not currently available to your account.')

    data = ResultService.calculate_election_results(election)
    chart_labels = [row['full_name'] for row in data['candidate_results']]
    chart_votes = [row['votes'] for row in data['candidate_results']]

    base_tpl = 'layouts/admin_base.html' if user.is_staff_portal else 'layouts/voter_base.html'
    return render(request, 'results/election_results_detail.html', {
        'active_nav': 'results',
        'base_template': base_tpl,
        'election': election,
        'result_data': data,
        'chart_labels_json': json.dumps(chart_labels),
        'chart_votes_json': json.dumps(chart_votes),
        'can_export': user.is_staff_portal and can_observe_election(user, election),
    })


@voter_required
def voter_results_list_view(request):
    elections = Election.objects.exclude(
        status__in=[Election.ElectionStatus.DRAFT, Election.ElectionStatus.CANCELLED]
    ).order_by('-end_time')
    visible = []
    for elec in elections:
        if elec.can_user_view_results(request.user):
            visible.append(ResultService.calculate_election_results(elec))
    return render(request, 'voter_panel/results_list.html', {
        'active_nav': 'results',
        'summaries': visible,
    })


@staff_portal_required
def export_csv_view(request, slug):
    election = get_object_or_404(Election, slug=slug)
    if not can_observe_election(request.user, election):
        raise PermissionDenied('You do not have permission to export results for this election.')

    csv_content = ResultService.export_results_csv(election)
    log_audit(
        action='RESULTS_EXPORTED_CSV',
        summary=f'Exported aggregated CSV results for "{election.title}".',
        actor=request.user,
        target_type='Election',
        target_id=election.pk,
        request=request,
    )
    response = HttpResponse(csv_content, content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="votedin_{election.slug}_results.csv"'
    return response


@staff_portal_required
def export_pdf_view(request, slug):
    election = get_object_or_404(Election, slug=slug)
    if not can_observe_election(request.user, election):
        raise PermissionDenied('You do not have permission to export PDF reports for this election.')

    pdf_bytes = ResultService.export_results_pdf(election)
    log_audit(
        action='RESULTS_EXPORTED_PDF',
        summary=f'Exported aggregated PDF report for "{election.title}".',
        actor=request.user,
        target_type='Election',
        target_id=election.pk,
        request=request,
    )
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="votedin_{election.slug}_report.pdf"'
    return response


@login_required
def printable_report_view(request, slug):
    election = get_object_or_404(Election, slug=slug)
    if not election.can_user_view_results(request.user):
        raise PermissionDenied('You cannot view or print this election report.')
    data = ResultService.calculate_election_results(election)
    return render(request, 'results/printable_report.html', {
        'election': election,
        'result_data': data,
    })
