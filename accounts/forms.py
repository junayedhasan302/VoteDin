from django import forms
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm
from accounts.models import User
from voters.models import Department, Institution, VoterProfile


class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username or Email', 'autocomplete': 'username'}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password', 'autocomplete': 'current-password'}),
    )


class VoterRegistrationForm(UserCreationForm):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'institutional@email.edu'}),
    )
    institution = forms.ModelChoiceField(
        queryset=Institution.objects.filter(is_active=True),
        required=False,
        empty_label='Select Institution / University',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.filter(is_active=True).select_related('institution'),
        required=False,
        empty_label='Select Department',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    student_id = forms.CharField(
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 21225103001'}),
    )
    intake = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 52'}),
    )

    class Meta:
        model = User
        fields = ['username', 'full_name', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Choose username'})
        self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Create strong password'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Confirm password'})

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email

    def clean(self):
        cleaned = super().clean()
        inst = cleaned.get('institution')
        dept = cleaned.get('department')
        sid = (cleaned.get('student_id') or '').strip()
        if dept and inst and dept.institution_id != inst.id:
            self.add_error('department', 'Selected department does not belong to the chosen institution.')
        if inst and sid:
            if VoterProfile.objects.filter(institution=inst, student_id=sid).exists():
                self.add_error('student_id', 'This Student ID is already registered under this institution.')
        return cleaned


class StaffUserCreateForm(UserCreationForm):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control'}),
    )
    role = forms.ChoiceField(
        choices=[
            (User.Role.ADMIN, 'Admin'),
            (User.Role.MANAGER, 'Manager'),
            (User.Role.JUDGE, 'Judge / Observer'),
            (User.Role.VOTER, 'Voter'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = User
        fields = ['username', 'full_name', 'email', 'role', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('username', 'password1', 'password2'):
            self.fields[name].widget.attrs.update({'class': 'form-control'})


class StaffUserRoleForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['full_name', 'email', 'role', 'is_active', 'is_email_verified']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_email_verified': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.is_super_admin:
            self.fields['role'].disabled = True
            self.fields['is_active'].disabled = True
        else:
            self.fields['role'].choices = [
                (User.Role.ADMIN, 'Admin'),
                (User.Role.MANAGER, 'Manager'),
                (User.Role.JUDGE, 'Judge / Observer'),
                (User.Role.VOTER, 'Voter'),
            ]


class StyledPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})
