import uuid
from django.conf import settings
from django.db import models
from candidates.models import Candidate
from elections.models import Election


class BallotParticipation(models.Model):
    """
    Records ONLY THAT a voter participated in an election.
    Deliberately contains NO foreign key or reference to AnonymousVote or Candidate
    to maintain secret ballot separation.
    """
    election = models.ForeignKey(
        Election,
        on_delete=models.CASCADE,
        related_name='participations',
    )
    voter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ballot_participations',
    )
    voted_at = models.DateTimeField(auto_now_add=True, db_index=True)
    receipt_code = models.CharField(max_length=32, unique=True, db_index=True)

    class Meta:
        ordering = ['-voted_at']
        indexes = [
            models.Index(fields=['election', 'voted_at']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['election', 'voter'],
                name='unique_voter_participation_per_election',
            ),
        ]

    def __str__(self):
        return f'Participation #{self.pk} — {self.election.slug}'


class AnonymousVote(models.Model):
    """
    Anonymous ballot record.
    Contains NO voter foreign key, NO username, NO IP address, and NO receipt_code.
    cast_bucket is coarsened to 5-minute windows to reduce timing correlation risk.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    election = models.ForeignKey(
        Election,
        on_delete=models.CASCADE,
        related_name='anonymous_votes',
    )
    ballot_hash = models.CharField(max_length=64, editable=False)
    cast_bucket = models.DateTimeField(db_index=True)

    class Meta:
        ordering = ['cast_bucket', 'id']
        indexes = [
            models.Index(fields=['election', 'cast_bucket']),
        ]

    def __str__(self):
        return f'AnonymousBallot {str(self.id)[:8]} — {self.election.slug}'


class AnonymousVoteSelection(models.Model):
    """
    Candidate selection(s) belonging to an AnonymousVote.
    rank=1 for single/multiple choice; rank=1..N for ranked choice (IRV).
    """
    vote = models.ForeignKey(
        AnonymousVote,
        on_delete=models.CASCADE,
        related_name='selections',
    )
    candidate = models.ForeignKey(
        Candidate,
        on_delete=models.CASCADE,
        related_name='vote_selections',
    )
    rank = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ['rank', 'id']
        indexes = [
            models.Index(fields=['candidate', 'rank']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['vote', 'candidate'],
                name='unique_candidate_per_anonymous_vote',
            ),
            models.UniqueConstraint(
                fields=['vote', 'rank'],
                name='unique_rank_per_anonymous_vote',
            ),
        ]

    def __str__(self):
        return f'Selection rank {self.rank} -> Candidate #{self.candidate_id}'
