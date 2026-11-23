from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import User
from accounts.permissions import (
    can_manage_election,
    get_accessible_elections_for_staff,
    staff_portal_required,
)
from audit.services import log_audit
from elections.models import Election
from eligibility.forms import EligibilityConditionForm, EligibilityRuleForm
from eligibility.models import EligibilityCondition, EligibilityRule, ManualEligibleVoter
from eligibility.services import EligibilityService


@staff_portal_required
def eligibility_overview_view(request):
    elections = get_accessible_elections_for_staff(request.user)
    rows = []
    for elec in elections:
        rule, _ = EligibilityRule.objects.get_or_create(election=elec)
        rows.append({
            'election': elec,
            'rule': rule,
            'eligible_count': EligibilityService.count_eligible_voters(elec),
            'manual_count': elec.manual_eligible_voters.count(),
            'can_manage': can_manage_election(request.user, elec),
        })
    return render(request, 'admin_panel/eligibility_overview.html', {
        'active_nav': 'eligibility',
        'rows': rows,
    })


@staff_portal_required
def eligibility_edit_view(request, election_pk):
    election = get_object_or_404(Election, pk=election_pk)
    if not can_manage_election(request.user, election):
        raise PermissionDenied('You do not have permission to edit eligibility for this election.')

    rule, _ = EligibilityRule.objects.get_or_create(
        election=election,
        defaults={'require_verified_identity': election.require_verified_identity},
    )
    form = EligibilityRuleForm(request.POST or None, instance=rule)
    condition_form = EligibilityConditionForm()

    if request.method == 'POST' and request.POST.get('action') == 'save_rule':
        if form.is_valid():
            saved_rule = form.save()
            election.require_verified_identity = saved_rule.require_verified_identity
            election.save(update_fields=['require_verified_identity', 'updated_at'])
            log_audit(
                action='ELIGIBILITY_RULE_UPDATED',
                summary=f'Updated eligibility rules for "{election.title}" (logic={saved_rule.logic_operator}, manual={saved_rule.use_manual_voter_list}).',
                actor=request.user,
                target_type='EligibilityRule',
                target_id=saved_rule.pk,
                request=request,
            )
            messages.success(request, f'Eligibility rules saved for "{election.title}".')
            return redirect('eligibility:eligibility_edit', election_pk=election.pk)

    elif request.method == 'POST' and request.POST.get('action') == 'add_condition':
        condition_form = EligibilityConditionForm(request.POST)
        if condition_form.is_valid():
            cond = condition_form.save(commit=False)
            cond.rule = rule
            cond.save()
            log_audit(
                action='ELIGIBILITY_CONDITION_ADDED',
                summary=f'Added custom eligibility condition ({cond}) to "{election.title}".',
                actor=request.user,
                target_type='EligibilityCondition',
                target_id=cond.pk,
                request=request,
            )
            messages.success(request, 'Custom eligibility condition added.')
            return redirect('eligibility:eligibility_edit', election_pk=election.pk)

    elif request.method == 'POST' and request.POST.get('action') == 'delete_condition':
        cond_id = request.POST.get('condition_id')
        if cond_id and cond_id.isdigit():
            EligibilityCondition.objects.filter(pk=int(cond_id), rule=rule).delete()
            messages.info(request, 'Custom condition removed.')
        return redirect('eligibility:eligibility_edit', election_pk=election.pk)

    elif request.method == 'POST' and request.POST.get('action') == 'update_manual_voters':
        selected_ids = [int(x) for x in request.POST.getlist('manual_voter_ids') if x.isdigit()]
        ManualEligibleVoter.objects.filter(election=election).exclude(voter_id__in=selected_ids).delete()
        existing_ids = set(
            ManualEligibleVoter.objects.filter(election=election).values_list('voter_id', flat=True)
        )
        valid_voters = User.objects.filter(role=User.Role.VOTER, id__in=selected_ids)
        for v in valid_voters:
            if v.id not in existing_ids:
                ManualEligibleVoter.objects.create(election=election, voter=v, added_by=request.user)
        log_audit(
            action='MANUAL_VOTER_LIST_UPDATED',
            summary=f'Updated manual voter list for "{election.title}" ({len(selected_ids)} voter(s)).',
            actor=request.user,
            target_type='Election',
            target_id=election.pk,
            request=request,
        )
        messages.success(request, f'Manual voter list updated ({len(selected_ids)} voter(s)).')
        return redirect('eligibility:eligibility_edit', election_pk=election.pk)

    # Live eligibility preview across all voters
    all_voters = list(
        User.objects.filter(role=User.Role.VOTER)
        .select_related('voter_profile', 'voter_profile__institution', 'voter_profile__department')
        .order_by('full_name')
    )
    manual_ids = set(ManualEligibleVoter.objects.filter(election=election).values_list('voter_id', flat=True))
    preview_rows = []
    eligible_total = 0
    for voter in all_voters:
        res = EligibilityService.evaluate(election, voter)
        if res.is_eligible:
            eligible_total += 1
        preview_rows.append({
            'voter': voter,
            'result': res,
            'in_manual': voter.id in manual_ids,
        })

    return render(request, 'admin_panel/eligibility_edit.html', {
        'active_nav': 'eligibility',
        'election': election,
        'rule': rule,
        'form': form,
        'condition_form': condition_form,
        'custom_conditions': rule.custom_conditions.all(),
        'preview_rows': preview_rows,
        'eligible_total': eligible_total,
        'total_voters': len(all_voters),
    })
