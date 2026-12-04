from django.contrib.auth.models import AbstractUser
from django.db import models
from core.validators import validate_image_upload


class User(AbstractUser):
    class Role(models.TextChoices):
        SUPER_ADMIN = 'SUPER_ADMIN', 'Super Admin'
        ADMIN = 'ADMIN', 'Admin'
        MANAGER = 'MANAGER', 'Manager'
        JUDGE = 'JUDGE', 'Judge / Observer'
        VOTER = 'VOTER', 'Voter'

    class Theme(models.TextChoices):
        LIGHT = 'light', 'Light'
        DARK = 'dark', 'Dark'

    class Language(models.TextChoices):
        EN = 'en', 'English'
        BN = 'bn', 'বাংলা'

    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.VOTER,
        db_index=True,
    )
    profile_photo = models.ImageField(
        upload_to='profiles/',
        blank=True,
        null=True,
        validators=[validate_image_upload],
    )
    is_email_verified = models.BooleanField(default=False)
    preferred_theme = models.CharField(
        max_length=10,
        choices=Theme.choices,
        default=Theme.DARK,
    )
    preferred_language = models.CharField(
        max_length=5,
        choices=Language.choices,
        default=Language.EN,
    )
    created_by = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_users',
    )
    updated_at = models.DateTimeField(auto_now=True)

    REQUIRED_FIELDS = ['email', 'full_name']

    class Meta:
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['role', 'is_active']),
            models.Index(fields=['email']),
        ]

    def __str__(self):
        return f'{self.full_name or self.username} ({self.get_role_display()})'

    def save(self, *args, **kwargs):
        if not self.full_name:
            combined = f'{self.first_name} {self.last_name}'.strip()
            self.full_name = combined or self.username
        if self.is_superuser and not self.pk and self.role != self.Role.SUPER_ADMIN:
            self.role = self.Role.SUPER_ADMIN
        if self.role == self.Role.SUPER_ADMIN:
            self.is_staff = True
            self.is_superuser = True
        elif self.role == self.Role.ADMIN:
            self.is_staff = True
            self.is_superuser = False
        else:
            self.is_staff = False
            self.is_superuser = False
        super().save(*args, **kwargs)

    @property
    def display_name(self):
        return self.full_name or self.username

    @property
    def is_super_admin(self):
        return self.role == self.Role.SUPER_ADMIN or self.is_superuser

    @property
    def is_admin_role(self):
        return self.role in (self.Role.SUPER_ADMIN, self.Role.ADMIN) or self.is_superuser

    @property
    def is_manager_role(self):
        return self.role == self.Role.MANAGER

    @property
    def is_judge_role(self):
        return self.role == self.Role.JUDGE

    @property
    def is_voter_role(self):
        return self.role == self.Role.VOTER

    @property
    def is_staff_portal(self):
        return self.role in (
            self.Role.SUPER_ADMIN,
            self.Role.ADMIN,
            self.Role.MANAGER,
            self.Role.JUDGE,
        ) or self.is_superuser


class LoginAttempt(models.Model):
    username = models.CharField(max_length=150, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True, db_index=True)
    was_successful = models.BooleanField(default=False)
    attempted_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-attempted_at']
        indexes = [
            models.Index(fields=['username', 'ip_address', 'attempted_at']),
        ]

    def __str__(self):
        status = 'OK' if self.was_successful else 'FAIL'
        return f'{self.username} [{self.ip_address}] {status}'
