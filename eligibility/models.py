from django.conf import settings
from django.db import models
from elections.models import Election
from voters.models import Department, Institution


class EligibilityRule(models.Model):
    class LogicOperator(models.TextChoices):
        AND = 'AND', 'Match ALL configured conditions (AND)'
        OR = 'OR', 'Match ANY configured condition (OR)'

    election = models.OneToOneField(
        Election,
        on_delete=models.CASCADE,
        related_name='eligibility_rule',
    )
    logic_operator = models.CharField(
        max_length=5,
        choices=LogicOperator.choices,
        default=LogicOperator.AND,
    )
    require_active_account = models.BooleanField(default=True)
    require_verified_identity = models.BooleanField(default=True)
    require_verified_email = models.BooleanField(default=False)
    use_manual_voter_list = models.BooleanField(
        default=False,
        help_text='Restrict election to manually selected voters (or combine with OR).',
    )
    allowed_institutions = models.ManyToManyField(
        Institution,
        blank=True,
        related_name='eligibility_rules',
    )
    allowed_departments = models.ManyToManyField(
        Department,
        blank=True,
        related_name='eligibility_rules',
    )
    allowed_intakes = models.CharField(
        max_length=255,
        blank=True,
        help_text='Comma-separated intakes/batches, e.g. 52, 53',
    )
    allowed_student_ids = models.TextField(
        blank=True,
        help_text='Comma or newline-separated student IDs or prefixes ending with *, e.g. 21225103*',
    )
    allowed_membership_statuses = models.CharField(
        max_length=255,
        blank=True,
        default='ACTIVE',
        help_text='Comma-separated statuses: ACTIVE, GRADUATED, ALUMNI, SUSPENDED, INACTIVE',
    )
    allowed_email_domains = models.CharField(
        max_length=255,
        blank=True,
        help_text='Comma-separated email domains, e.g. bubt.edu.bd',
    )
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Eligibility Rule'
        verbose_name_plural = 'Eligibility Rules'

    def __str__(self):
        return f'Eligibility Rule — {self.election.title} ({self.logic_operator})'

    def parse_list(self, raw_value: str) -> list[str]:
        if not raw_value:
            return []
        normalized = raw_value.replace('\n', ',').replace(';', ',')
        return [item.strip() for item in normalized.split(',') if item.strip()]


class EligibilityCondition(models.Model):
    """
    Optional granular condition rows for advanced custom eligibility criteria.
    Evaluated alongside structured EligibilityRule fields using rule.logic_operator.
    """
    class FieldName(models.TextChoices):
        INSTITUTION_CODE = 'institution_code', 'Institution Code'
        DEPARTMENT_CODE = 'department_code', 'Department Code'
        INTAKE = 'intake', 'Intake / Batch'
        STUDENT_ID = 'student_id', 'Student ID'
        MEMBERSHIP_STATUS = 'membership_status', 'Membership Status'
        EMAIL_DOMAIN = 'email_domain', 'Email Domain'

    class Operator(models.TextChoices):
        EQUALS = 'equals', 'Equals'
        NOT_EQUALS = 'not_equals', 'Does Not Equal'
        STARTS_WITH = 'starts_with', 'Starts With'
        CONTAINS = 'contains', 'Contains'
        IN_LIST = 'in_list', 'In Comma-Separated List'

    rule = models.ForeignKey(
        EligibilityRule,
        on_delete=models.CASCADE,
        related_name='custom_conditions',
    )
    field_name = models.CharField(max_length=40, choices=FieldName.choices)
    operator = models.CharField(max_length=20, choices=Operator.choices, default=Operator.EQUALS)
    value = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.field_name} {self.operator} {self.value}'


class ManualEligibleVoter(models.Model):
    election = models.ForeignKey(
        Election,
        on_delete=models.CASCADE,
        related_name='manual_eligible_voters',
    )
    voter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='manual_election_eligibilities',
    )
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='manual_voters_added',
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-added_at']
        constraints = [
            models.UniqueConstraint(
                fields=['election', 'voter'],
                name='unique_manual_voter_per_election',
            ),
        ]

    def __str__(self):
        return f'{self.voter.username} -> {self.election.title}'
