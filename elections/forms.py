from django import forms
from django.utils import timezone
from accounts.models import User
from elections.models import Election


class ElectionForm(forms.ModelForm):
    start_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
    )
    end_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
    )

    class Meta:
        model = Election
        fields = [
            'title', 'description', 'election_type', 'cover_image',
            'start_time', 'end_time', 'status', 'voting_method',
            'max_choices', 'result_visibility', 'require_verified_identity',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. CSE Department Council Election 2026'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'election_type': forms.Select(attrs={'class': 'form-select'}),
            'cover_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'voting_method': forms.Select(attrs={'class': 'form-select'}),
            'max_choices': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 20}),
            'result_visibility': forms.Select(attrs={'class': 'form-select'}),
            'require_verified_identity': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            if self.instance.start_time:
                self.initial['start_time'] = timezone.localtime(self.instance.start_time).strftime('%Y-%m-%dT%H:%M')
            if self.instance.end_time:
                self.initial['end_time'] = timezone.localtime(self.instance.end_time).strftime('%Y-%m-%dT%H:%M')
            # Lock critical ballot-structure fields if ballots have already been cast
            if self.instance.has_ballots:
                self.fields['voting_method'].disabled = True
                self.fields['max_choices'].disabled = True
                self.fields['voting_method'].help_text = 'Locked because ballots have already been cast.'
                self.fields['max_choices'].help_text = 'Locked because ballots have already been cast.'
            # Prevent silent reopening of completed elections via edit form
            if self.instance.status == Election.ElectionStatus.COMPLETED:
                self.fields['status'].disabled = True
                self.fields['status'].help_text = 'Completed elections require the explicit Reopen workflow.'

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
