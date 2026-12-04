import os
import uuid
from django.conf import settings
from django.db import models
from django.db.models import Q
from core.validators import validate_document_upload


def verification_doc_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f'verification_docs/{uuid.uuid4().hex}{ext}'


class Institution(models.Model):
    name = models.CharField(max_length=200, unique=True)
    code = models.CharField(max_length=30, unique=True)
    email_domain = models.CharField(
        max_length=120,
        blank=True,
        help_text='Institutional email domain, e.g. bubt.edu.bd',
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.code})'


class Department(models.Model):
    institution = models.ForeignKey(
        Institution,
        on_delete=models.CASCADE,
        related_name='departments',
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['institution__code', 'code']
        constraints = [
            models.UniqueConstraint(
                fields=['institution', 'code'],
                name='unique_department_code_per_institution',
            ),
        ]

    def __str__(self):
        return f'{self.code} — {self.name} ({self.institution.code})'


class VoterProfile(models.Model):
    class MembershipStatus(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        GRADUATED = 'GRADUATED', 'Graduated'
        SUSPENDED = 'SUSPENDED', 'Suspended'
        ALUMNI = 'ALUMNI', 'Alumni'
        INACTIVE = 'INACTIVE', 'Inactive'

    class VerificationStatus(models.TextChoices):
        UNVERIFIED = 'UNVERIFIED', 'Unverified'
        PENDING = 'PENDING', 'Pending Review'
        VERIFIED = 'VERIFIED', 'Verified'
        REJECTED = 'REJECTED', 'Rejected'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='voter_profile',
    )
    institution = models.ForeignKey(
        Institution,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='voters',
    )
    department = models.ForeignKey(
        Department,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='voters',
    )
    student_id = models.CharField(max_length=50, blank=True, db_index=True)
    intake = models.CharField(max_length=30, blank=True, db_index=True, help_text='Intake / Batch')
    membership_status = models.CharField(
        max_length=20,
        choices=MembershipStatus.choices,
        default=MembershipStatus.ACTIVE,
        db_index=True,
    )
    identity_verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.UNVERIFIED,
        db_index=True,
    )
    verification_document = models.FileField(
        upload_to=verification_doc_upload_path,
        blank=True,
        null=True,
        validators=[validate_document_upload],
    )
    verification_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    submitted_for_verification_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='verified_voter_profiles',
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['identity_verification_status', 'membership_status']),
            models.Index(fields=['department', 'intake']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['institution', 'student_id'],
                condition=~Q(student_id='') & Q(institution__isnull=False),
                name='unique_student_id_per_institution',
            ),
        ]

    def __str__(self):
        return f'{self.user.display_name} ({self.student_id or "No ID"})'

    @property
    def is_verified(self):
        return self.identity_verification_status == self.VerificationStatus.VERIFIED
