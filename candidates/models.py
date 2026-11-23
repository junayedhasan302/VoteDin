from django.conf import settings
from django.db import models
from core.validators import validate_image_upload
from elections.models import Election


class Candidate(models.Model):
    class ApprovalStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        WITHDRAWN = 'WITHDRAWN', 'Withdrawn'

    election = models.ForeignKey(
        Election,
        on_delete=models.CASCADE,
        related_name='candidates',
    )
    full_name = models.CharField(max_length=150)
    photo = models.ImageField(
        upload_to='candidates/',
        blank=True,
        null=True,
        validators=[validate_image_upload],
    )
    description = models.TextField(blank=True)
    affiliation = models.CharField(
        max_length=150,
        blank=True,
        help_text='Department, faculty, club, or panel affiliation',
    )
    symbol = models.CharField(
        max_length=80,
        help_text='Unique ballot symbol or identifier within the election',
    )
    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.APPROVED,
        db_index=True,
    )
    display_order = models.PositiveSmallIntegerField(default=0)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_candidates',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', 'full_name']
        indexes = [
            models.Index(fields=['election', 'approval_status']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['election', 'symbol'],
                name='unique_candidate_symbol_per_election',
            ),
            models.UniqueConstraint(
                fields=['election', 'full_name'],
                name='unique_candidate_name_per_election',
            ),
        ]

    def __str__(self):
        return f'{self.full_name} ({self.symbol}) — {self.election.title}'
