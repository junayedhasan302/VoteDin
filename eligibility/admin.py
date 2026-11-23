from django.contrib import admin
from eligibility.models import EligibilityCondition, EligibilityRule, ManualEligibleVoter


@admin.register(EligibilityRule)
class EligibilityRuleAdmin(admin.ModelAdmin):
    list_display = ('election', 'logic_operator', 'require_verified_identity', 'use_manual_voter_list')


@admin.register(EligibilityCondition)
class EligibilityConditionAdmin(admin.ModelAdmin):
    list_display = ('rule', 'field_name', 'operator', 'value')


@admin.register(ManualEligibleVoter)
class ManualEligibleVoterAdmin(admin.ModelAdmin):
    list_display = ('election', 'voter', 'added_by', 'added_at')
