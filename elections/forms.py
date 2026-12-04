from datetime import timedelta
from django import forms
from django.utils import timezone
from accounts.models import User
from elections.models import Election
from voters.models import Department, Institution


class ElectionForm(forms.ModelForm):
    ELIGIBILITY_PRESETS = [
        ('ALL_APPROVED', 'All Approved Voters'),
        ('INSTITUTION', 'Specific University / Institution'),
        ('DEPARTMENT', 'Specific Department'),
        ('DEPT_INTAKE', 'Specific Department & Intake / Batch'),
        ('MANUAL_LIST', 'Manually Selected Voters Only'),
    ]

    start_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
    )
    end_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
    )
    eligibility_preset = forms.ChoiceField(
        choices=ELIGIBILITY_PRESETS,
        initial='ALL_APPROVED',
        required=False,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_eligibility_preset'}),
    )
    target_institution = forms.ModelChoiceField(
        queryset=Institution.objects.filter(is_active=True),
        required=False,
        empty_label='Select Institution',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    target_department = forms.ModelChoiceField(
        queryset=Department.objects.filter(is_active=True).select_related('institution'),
        required=False,
        empty_label='Select Department',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    target_intake = forms.CharField(
        max_length=60,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 52 or 52, 53'}),
    )

    class Meta:
        model = Election
        fields = [
            'title', 'description', 'election_type', 'cover_image',
            'start_time', 'end_time', 'voting_method',
            'max_choices', 'result_visibility', 'require_verified_identity',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. CSE Department Council Election 2026'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe the purpose of this election...'}),
            'election_type': forms.Select(attrs={'class': 'form-select'}),
            'cover_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'voting_method': forms.Select(attrs={'class': 'form-select', 'id': 'id_voting_method'}),
            'max_choices': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 20}),
            'result_visibility': forms.Select(attrs={'class': 'form-select'}),
            'require_verified_identity': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if self.instance and self.instance.pk:
            if self.instance.start_time:
                self.initial['start_time'] = timezone.localtime(self.instance.start_time).strftime('%Y-%m-%dT%H:%M')
            if self.instance.end_time:
                self.initial['end_time'] = timezone.localtime(self.instance.end_time).strftime('%Y-%m-%dT%H:%M')
            if self.instance.has_ballots or self.instance.status != Election.ElectionStatus.DRAFT:
                self.fields['voting_method'].disabled = True
                self.fields['max_choices'].disabled = True
                self.fields['voting_method'].help_text = 'Locked once the election is opened or ballots exist.'
                self.fields['max_choices'].help_text = 'Locked once the election is opened or ballots exist.'
        else:
            now = timezone.localtime()
            self.initial.setdefault('start_time', (now + timedelta(minutes=15)).strftime('%Y-%m-%dT%H:%M'))
            self.initial.setdefault('end_time', (now + timedelta(days=3)).strftime('%Y-%m-%dT%H:%M'))

        # Only Admins / Super Admins may alter result_visibility (prevents Manager from exposing live tallies)
        if user and not user.is_admin_role:
            self.fields['result_visibility'].disabled = True
            self.fields['result_visibility'].help_text = 'Only Administrators can change result visibility.'

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_time')
        end = cleaned.get('end_time')
        if start and end and end <= start:
            self.add_error('end_time', 'End time must be later than start time.')
        method = cleaned.get('voting_method')
        max_c = cleaned.get('max_choices') or 1
        if method == Election.VotingMethod.SINGLE_CHOICE:
            cleaned['max_choices'] = 1
        elif method == Election.VotingMethod.MULTIPLE_CHOICE and max_c < 2:
            self.add_error('max_choices', 'Multiple choice elections require max_choices >= 2.')

        preset = cleaned.get('eligibility_preset')
        if not (self.instance and self.instance.pk):
            if preset == 'INSTITUTION' and not cleaned.get('target_institution'):
                self.add_error('target_institution', 'Please select an institution for this eligibility preset.')
            elif preset == 'DEPARTMENT' and not cleaned.get('target_department'):
                self.add_error('target_department', 'Please select a department for this eligibility preset.')
            elif preset == 'DEPT_INTAKE':
                if not cleaned.get('target_department'):
                    self.add_error('target_department', 'Please select a department.')
                if not (cleaned.get('target_intake') or '').strip():
                    self.add_error('target_intake', 'Please specify at least one intake/batch (e.g. 52).')
        return cleaned


class AssignRoleElectionForm(forms.Form):
    election = forms.ModelChoiceField(
        queryset=Election.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    user = forms.ModelChoiceField(
        queryset=User.objects.none(),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def __init__(self, role_type, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['user'].queryset = User.objects.filter(role=role_type, is_active=True).order_by('full_name')
