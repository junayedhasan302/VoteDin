from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify
from core.validators import validate_image_upload


class Election(models.Model):
    class ElectionType(models.TextChoices):
        UNIVERSITY = 'UNIVERSITY', 'University Election'
        DEPARTMENT = 'DEPARTMENT', 'Department Election'
        CLASS_REP = 'CLASS_REP', 'Class Representative Election'
        GENERAL = 'GENERAL', 'General Election'
        CLUB = 'CLUB', 'Club / Organization Election'
        CUSTOM = 'CUSTOM', 'Custom Election'

    class ElectionStatus(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        PUBLISHED = 'PUBLISHED', 'Published'
        UPCOMING = 'UPCOMING', 'Upcoming'
        ACTIVE = 'ACTIVE', 'Active'
        PAUSED = 'PAUSED', 'Paused'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    class VotingMethod(models.TextChoices):
        SINGLE_CHOICE = 'SINGLE_CHOICE', 'Single Choice'
        MULTIPLE_CHOICE = 'MULTIPLE_CHOICE', 'Multiple Choice'
        RANKED_CHOICE = 'RANKED_CHOICE', 'Ranked Choice (IRV)'

    class ResultVisibility(models.TextChoices):
        HIDDEN_UNTIL_END = 'HIDDEN_UNTIL_END', 'Hidden Until Election Completion'
        LIVE_AGGREGATED = 'LIVE_AGGREGATED', 'Live Aggregated Results'
        AFTER_COMPLETION = 'AFTER_COMPLETION', 'Published After Completion'

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    election_type = models.CharField(
        max_length=30,
        choices=ElectionType.choices,
        default=ElectionType.GENERAL,
        db_index=True,
    )
    cover_image = models.ImageField(
        upload_to='election_covers/',
        blank=True,
        null=True,
        validators=[validate_image_upload],
    )
    start_time = models.DateTimeField(db_index=True)
    end_time = models.DateTimeField(db_index=True)
    status = models.CharField(
        max_length=20,
        choices=ElectionStatus.choices,
        default=ElectionStatus.DRAFT,
        db_index=True,
    )
    voting_method = models.CharField(
        max_length=20,
        choices=VotingMethod.choices,
        default=VotingMethod.SINGLE_CHOICE,
    )
    max_choices = models.PositiveSmallIntegerField(
        default=1,
        help_text='Maximum candidates a voter may select (for Multiple Choice).',
    )
    result_visibility = models.CharField(
        max_length=30,
        choices=ResultVisibility.choices,
        default=ResultVisibility.AFTER_COMPLETION,
    )
    results_published = models.BooleanField(default=False)
    results_published_at = models.DateTimeField(null=True, blank=True)
    require_verified_identity = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_elections',
    )
    reopened_reason = models.TextField(blank=True)
    reopened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reopened_elections',
    )
    reopened_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_time', '-created_at']
        indexes = [
            models.Index(fields=['status', 'start_time', 'end_time']),
            models.Index(fields=['election_type']),
        ]

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError({'end_time': 'End time must be after start time.'})
        if self.voting_method == self.VotingMethod.SINGLE_CHOICE:
            self.max_choices = 1
        elif self.voting_method == self.VotingMethod.MULTIPLE_CHOICE and self.max_choices < 2:
            raise ValidationError({'max_choices': 'Multiple choice elections must allow at least 2 selections.'})

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)[:180] or 'election'
            candidate_slug = base_slug
            counter = 1
            while Election.objects.filter(slug=candidate_slug).exclude(pk=self.pk).exists():
                candidate_slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = candidate_slug
        if self.voting_method == self.VotingMethod.SINGLE_CHOICE:
            self.max_choices = 1
        super().save(*args, **kwargs)

    @property
    def effective_status(self):
        """
        Determines live status combining administrative status and start/end schedule.
        Explicit administrative holds (DRAFT, PAUSED, COMPLETED, CANCELLED) take precedence.
        """
        if self.status in (
            self.ElectionStatus.DRAFT,
            self.ElectionStatus.PAUSED,
            self.ElectionStatus.COMPLETED,
            self.ElectionStatus.CANCELLED,
        ):
            return self.status
        now = timezone.now()
        if now < self.start_time:
            return self.ElectionStatus.UPCOMING
        if self.start_time <= now <= self.end_time:
            return self.ElectionStatus.ACTIVE
        return self.ElectionStatus.COMPLETED

    @property
    def effective_status_display(self):
        return dict(self.ElectionStatus.choices).get(self.effective_status, self.effective_status)

    @property
    def is_voting_open(self):
        if self.status not in (
            self.ElectionStatus.PUBLISHED,
            self.ElectionStatus.UPCOMING,
            self.ElectionStatus.ACTIVE,
        ):
            return False
        now = timezone.now()
        return self.start_time <= now <= self.end_time

    @property
    def has_started(self):
        return timezone.now() >= self.start_time

    @property
    def has_ended(self):
        return self.status == self.ElectionStatus.COMPLETED or timezone.now() > self.end_time

    @property
    def has_ballots(self):
        return self.participations.exists()

    def can_user_view_results(self, user):
        if not user or not user.is_authenticated:
            return False
        if user.is_admin_role:
            return True
        if user.is_manager_role and self.manager_assignments.filter(user=user).exists():
            return True
        if user.is_judge_role and self.judge_assignments.filter(user=user).exists():
            return True
        # Voters
        if self.result_visibility == self.ResultVisibility.LIVE_AGGREGATED:
            return self.effective_status in (self.ElectionStatus.ACTIVE, self.ElectionStatus.COMPLETED) or self.results_published
        if self.result_visibility == self.ResultVisibility.HIDDEN_UNTIL_END:
            return self.effective_status == self.ElectionStatus.COMPLETED
        # AFTER_COMPLETION
        return self.effective_status == self.ElectionStatus.COMPLETED and self.results_published


class ElectionManager(models.Model):
    election = models.ForeignKey(
        Election,
        on_delete=models.CASCADE,
        related_name='manager_assignments',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='managed_elections',
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='manager_assignments_made',
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-assigned_at']
        constraints = [
            models.UniqueConstraint(
                fields=['election', 'user'],
                name='unique_manager_per_election',
            ),
        ]

    def __str__(self):
        return f'{self.user.display_name} -> {self.election.title}'


class ElectionJudge(models.Model):
    election = models.ForeignKey(
        Election,
        on_delete=models.CASCADE,
        related_name='judge_assignments',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='judged_elections',
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='judge_assignments_made',
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-assigned_at']
        constraints = [
            models.UniqueConstraint(
                fields=['election', 'user'],
                name='unique_judge_per_election',
            ),
        ]

    def __str__(self):
        return f'{self.user.display_name} -> {self.election.title}'
