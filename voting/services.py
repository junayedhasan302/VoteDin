import hashlib
import secrets
from datetime import timedelta
from django.db import IntegrityError, transaction
from django.utils import timezone
from audit.services import log_audit
from candidates.models import Candidate
from elections.models import Election
from eligibility.services import EligibilityService
from notifications.models import Notification
from notifications.services import notify_user
from voting.models import AnonymousVote, AnonymousVoteSelection, BallotParticipation


class VotingError(Exception):
    """Raised when a vote submission fails validation or security checks."""


def _coarsen_timestamp(dt, minutes: int = 5):
    """
    Rounds a timestamp down to the nearest N-minute bucket so anonymous votes
    cannot be trivially matched to BallotParticipation by exact microsecond timestamp.
    """
    floored_minute = (dt.minute // minutes) * minutes
    return dt.replace(minute=floored_minute, second=0, microsecond=0)


class VotingService:
    """
    Handles transactional ballot submission with strict Secret Ballot separation:
    1. Re-validates election status & time window.
    2. Re-evaluates EligibilityService on the backend.
    3. Enforces one-vote-per-election via DB UniqueConstraint on BallotParticipation.
    4. Writes AnonymousVote + AnonymousVoteSelection WITHOUT any link to the voter.
    """

    @staticmethod
    def has_voted(election: Election, user) -> bool:
        if not user or not user.is_authenticated:
            return False
        return BallotParticipation.objects.filter(election=election, voter=user).exists()

    @classmethod
    def cast_vote(
        cls,
        election: Election,
        user,
        candidate_ids: list[int] | None = None,
        ranked_choices: dict[int, int] | None = None,
        request=None,
    ) -> BallotParticipation:
        """
        Submits a ballot atomically.
        - SINGLE_CHOICE: pass candidate_ids=[id]
        - MULTIPLE_CHOICE: pass candidate_ids=[id1, id2, ...]
        - RANKED_CHOICE: pass ranked_choices={candidate_id: rank_int, ...}

        Banglish Beginner Note:
        - `with transaction.atomic():` mane holo puro block ta ekta single kaj;
          majhpothe kono error hole kono partial data DB te save hobe na (rollback hobe).
        - Ekjon voter double-click korle ba 2 tab theke eksathe vote dile,
          BallotParticipation er UniqueConstraint(election, voter) IntegrityError diye
          2nd vote ta block kore dey.
        - Secret Ballot: BallotParticipation e voter ache kintu candidate nei;
          AnonymousVote e candidate ache kintu voter nei.
        """
        with transaction.atomic():
            # Re-fetch fresh election state inside transaction
            fresh_election = Election.objects.get(pk=election.pk)
            now = timezone.now()

            # 1. Election status & timing checks
            if fresh_election.status == Election.ElectionStatus.DRAFT:
                raise VotingError('This election is still in Draft status and not accepting votes.')
            if fresh_election.status == Election.ElectionStatus.PAUSED:
                raise VotingError('Voting for this election is currently paused.')
            if fresh_election.status == Election.ElectionStatus.CANCELLED:
                raise VotingError('This election has been cancelled.')
            if fresh_election.status == Election.ElectionStatus.COMPLETED:
                raise VotingError('This election is already completed.')
            if now < fresh_election.start_time:
                raise VotingError('Voting has not started yet for this election.')
            if now > fresh_election.end_time:
                raise VotingError('The voting period for this election has ended.')

            # 2. Re-check eligibility immediately before recording vote
            eligibility = EligibilityService.evaluate(fresh_election, user)
            if not eligibility.is_eligible:
                raise VotingError(f'Not eligible to vote: {eligibility.summary}')

            # 3. Pre-check duplicate vote
            if BallotParticipation.objects.filter(election=fresh_election, voter=user).exists():
                raise VotingError('You have already cast your ballot in this election.')

            # 4. Validate candidates belong to this election & are approved
            approved_candidates = {
                c.id: c
                for c in Candidate.objects.filter(
                    election=fresh_election,
                    approval_status=Candidate.ApprovalStatus.APPROVED,
                )
            }
            if not approved_candidates:
                raise VotingError('No approved candidates are available in this election.')

            ordered_selections: list[tuple[Candidate, int]] = []

            if fresh_election.voting_method == Election.VotingMethod.SINGLE_CHOICE:
                ids = [int(cid) for cid in (candidate_ids or [])]
                unique_ids = list(dict.fromkeys(ids))
                if len(unique_ids) != 1:
                    raise VotingError('Please select exactly one candidate.')
                cid = unique_ids[0]
                if cid not in approved_candidates:
                    raise VotingError('Selected candidate is invalid or not approved for this election.')
                ordered_selections = [(approved_candidates[cid], 1)]

            elif fresh_election.voting_method == Election.VotingMethod.MULTIPLE_CHOICE:
                ids = [int(cid) for cid in (candidate_ids or [])]
                unique_ids = list(dict.fromkeys(ids))
                if not unique_ids:
                    raise VotingError('Please select at least one candidate.')
                if len(unique_ids) > fresh_election.max_choices:
                    raise VotingError(f'You may select at most {fresh_election.max_choices} candidate(s).')
                for idx, cid in enumerate(unique_ids, start=1):
                    if cid not in approved_candidates:
                        raise VotingError('One or more selected candidates are invalid for this election.')
                    ordered_selections.append((approved_candidates[cid], idx))

            elif fresh_election.voting_method == Election.VotingMethod.RANKED_CHOICE:
                if not ranked_choices:
                    raise VotingError('Please rank at least one candidate.')
                parsed_ranks: list[tuple[int, int]] = []
                seen_ranks = set()
                for cid_raw, rank_raw in ranked_choices.items():
                    cid = int(cid_raw)
                    rank = int(rank_raw)
                    if cid not in approved_candidates:
                        raise VotingError('One or more ranked candidates are invalid for this election.')
                    if rank < 1 or rank > len(approved_candidates):
                        raise VotingError(f'Rank must be between 1 and {len(approved_candidates)}.')
                    if rank in seen_ranks:
                        raise VotingError('Each ranked candidate must have a unique preference rank.')
                    seen_ranks.add(rank)
                    parsed_ranks.append((cid, rank))

                expected_ranks = set(range(1, len(parsed_ranks) + 1))
                if seen_ranks != expected_ranks:
                    raise VotingError('Ranks must be consecutive starting from 1 (e.g. 1, 2, 3) with no gaps.')

                parsed_ranks.sort(key=lambda pair: pair[1])
                ordered_selections = [(approved_candidates[cid], rank) for cid, rank in parsed_ranks]
            else:
                raise VotingError('Unsupported voting method.')

            # 5. Record participation FIRST — DB unique constraint guarantees no concurrent double-voting
            receipt_code = f'VD-{secrets.token_hex(6).upper()}'
            try:
                participation = BallotParticipation.objects.create(
                    election=fresh_election,
                    voter=user,
                    receipt_code=receipt_code,
                )
            except IntegrityError:
                raise VotingError('Duplicate vote rejected: you have already participated in this election.')

            # 6. Record completely separate AnonymousVote + AnonymousVoteSelection (NO voter FK / NO receipt link)
            salt = secrets.token_hex(16)
            hash_payload = f'{fresh_election.id}:{salt}:' + ','.join(
                f'{cand.id}:{rank}' for cand, rank in ordered_selections
            )
            ballot_hash = hashlib.sha256(hash_payload.encode('utf-8')).hexdigest()

            anon_vote = AnonymousVote.objects.create(
                election=fresh_election,
                ballot_hash=ballot_hash,
                cast_bucket=_coarsen_timestamp(now, minutes=5),
            )
            AnonymousVoteSelection.objects.bulk_create([
                AnonymousVoteSelection(vote=anon_vote, candidate=cand, rank=rank)
                for cand, rank in ordered_selections
            ])

            # 7. Notify voter without mentioning any candidate choice
            notify_user(
                recipient=user,
                title=f'Ballot Confirmed: {fresh_election.title}',
                message=f'Your anonymous ballot has been recorded. Confirmation receipt: {receipt_code}.',
                category=Notification.Category.VOTE,
                link='/voter/participation/',
            )

            # 8. Audit participation event ONLY — strictly zero candidate information
            log_audit(
                action='BALLOT_PARTICIPATION_RECORDED',
                summary=f'Voter {user.username} recorded participation in election "{fresh_election.title}".',
                actor=user,
                target_type='Election',
                target_id=fresh_election.pk,
                metadata={'election_slug': fresh_election.slug, 'receipt_code': receipt_code},
                request=request,
            )

            return participation
