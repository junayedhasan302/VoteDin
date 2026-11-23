from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Category(models.TextChoices):
        SYSTEM = 'SYSTEM', 'System'
        ELECTION = 'ELECTION', 'Election'
        VERIFICATION = 'VERIFICATION', 'Verification'
        VOTE = 'VOTE', 'Vote Confirmation'
        SECURITY = 'SECURITY', 'Security'

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.SYSTEM,
        db_index=True,
    )
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read', 'created_at']),
        ]

    def __str__(self):
        return f'{self.recipient.username}: {self.title}'
