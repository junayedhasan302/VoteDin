from django import forms
from accounts.models import User
from voters.models import Department, Institution, VoterProfile


class AdminCreateVoterForm(forms.Form):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control'}))
    password = forms.CharField(
        min_length=8,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Temporary initial password (min 8 chars)'}),
    )
    institution = forms.ModelChoiceField(
        queryset=Institution.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.filter(is_active=True).select_related('institution'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    student_id = forms.CharField(max_length=50, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    intake = forms.CharField(max_length=30, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    membership_status = forms.ChoiceField(
        choices=VoterProfile.MembershipStatus.choices,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    identity_verification_status = forms.ChoiceField(
        choices=VoterProfile.VerificationStatus.choices,
        initial=VoterProfile.VerificationStatus.VERIFIED,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    is_email_verified = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )

    def clean_username(self):
        uname = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=uname).exists():
            raise forms.ValidationError('Username already exists.')
        return uname

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Email already exists.')
        return email


class AdminEditVoterForm(forms.ModelForm):
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control'}))
    is_active = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}))
    is_email_verified = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}))

    class Meta:
        model = VoterProfile
        fields = [
            'institution', 'department', 'student_id', 'intake',
            'membership_status', 'identity_verification_status', 'phone',
        ]
        widgets = {
            'institution': forms.Select(attrs={'class': 'form-select'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'student_id': forms.TextInput(attrs={'class': 'form-control'}),
            'intake': forms.TextInput(attrs={'class': 'form-control'}),
            'membership_status': forms.Select(attrs={'class': 'form-select'}),
            'identity_verification_status': forms.Select(attrs={'class': 'form-select'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['full_name'].initial = self.instance.user.full_name
            self.fields['email'].initial = self.instance.user.email
            self.fields['is_active'].initial = self.instance.user.is_active
            self.fields['is_email_verified'].initial = self.instance.user.is_email_verified


class VoterSelfProfileForm(forms.ModelForm):
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))
    profile_photo = forms.ImageField(required=False, widget=forms.ClearableFileInput(attrs={'class': 'form-control'}))

    class Meta:
        model = VoterProfile
        fields = [
            'institution', 'department', 'student_id', 'intake',
            'phone', 'verification_document', 'verification_notes',
        ]
        widgets = {
            'institution': forms.Select(attrs={'class': 'form-select'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'student_id': forms.TextInput(attrs={'class': 'form-control'}),
            'intake': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'verification_document': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'verification_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Optional note for identity reviewer (e.g. Student ID card / department info)'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['full_name'].initial = self.instance.user.full_name


class InstitutionForm(forms.ModelForm):
    class Meta:
        model = Institution
        fields = ['name', 'code', 'email_domain', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'University / Institution Name'}),
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. BUBT'}),
            'email_domain': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. bubt.edu.bd'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['institution', 'name', 'code', 'is_active']
        widgets = {
            'institution': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Computer Science & Engineering'}),
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. CSE'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
