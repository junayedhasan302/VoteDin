from django import forms
from eligibility.models import EligibilityCondition, EligibilityRule
from voters.models import Department, Institution


class EligibilityRuleForm(forms.ModelForm):
    allowed_institutions = forms.ModelMultipleChoiceField(
        queryset=Institution.objects.filter(is_active=True),
        required=False,
        widget=forms.CheckboxSelectMultiple(),
    )
    allowed_departments = forms.ModelMultipleChoiceField(
        queryset=Department.objects.filter(is_active=True).select_related('institution'),
        required=False,
        widget=forms.CheckboxSelectMultiple(),
    )

    class Meta:
        model = EligibilityRule
        fields = [
            'logic_operator',
            'require_active_account',
            'require_verified_identity',
            'require_verified_email',
            'use_manual_voter_list',
            'allowed_institutions',
            'allowed_departments',
            'allowed_intakes',
            'allowed_student_ids',
            'allowed_membership_statuses',
            'allowed_email_domains',
            'notes',
        ]
        widgets = {
            'logic_operator': forms.Select(attrs={'class': 'form-select'}),
            'require_active_account': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'require_verified_identity': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'require_verified_email': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'use_manual_voter_list': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'allowed_intakes': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 52, 53'}),
            'allowed_student_ids': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'e.g. 21225103001, 21225103*'}),
            'allowed_membership_statuses': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. ACTIVE'}),
            'allowed_email_domains': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. bubt.edu.bd'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class EligibilityConditionForm(forms.ModelForm):
    class Meta:
        model = EligibilityCondition
        fields = ['field_name', 'operator', 'value']
        widgets = {
            'field_name': forms.Select(attrs={'class': 'form-select'}),
            'operator': forms.Select(attrs={'class': 'form-select'}),
            'value': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Target value'}),
        }
