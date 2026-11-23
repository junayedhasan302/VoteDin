from django import forms
from candidates.models import Candidate
from elections.models import Election


class CandidateForm(forms.ModelForm):
    class Meta:
        model = Candidate
        fields = [
            'election', 'full_name', 'symbol', 'affiliation',
            'description', 'photo', 'approval_status', 'display_order',
        ]
        widgets = {
            'election': forms.Select(attrs={'class': 'form-select'}),
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Candidate Full Name'}),
            'symbol': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Compass, Torch, C-01'}),
            'affiliation': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. CSE Department / Progressive Panel'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'photo': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'approval_status': forms.Select(attrs={'class': 'form-select'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }

    def __init__(self, allowed_elections=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if allowed_elections is not None:
            self.fields['election'].queryset = allowed_elections
        if self.instance and self.instance.pk and self.instance.election.has_ballots:
            self.fields['election'].disabled = True
            self.fields['election'].help_text = 'Cannot move candidate after voting has started.'

    def clean(self):
        cleaned = super().clean()
        election = cleaned.get('election')
        symbol = (cleaned.get('symbol') or '').strip()
        full_name = (cleaned.get('full_name') or '').strip()
        if election and symbol:
            qs = Candidate.objects.filter(election=election, symbol__iexact=symbol)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error('symbol', 'This symbol is already assigned to another candidate in this election.')
        if election and full_name:
            qs = Candidate.objects.filter(election=election, full_name__iexact=full_name)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error('full_name', 'A candidate with this name is already registered in this election.')
        return cleaned
