# Entity-Relationship Diagram (ERD) — VoteDin

## 1. Visual Schema Diagram

```mermaid
erDiagram
    User ||--o| VoterProfile : "has profile"
    Institution ||--o{ Department : "contains"
    Institution ||--o{ VoterProfile : "enrolls"
    Department ||--o{ VoterProfile : "belongs to"

    User ||--o{ Election : "creates"
    Election ||--o{ Candidate : "includes"
    Election ||--|| EligibilityRule : "governed by"
    EligibilityRule ||--o{ EligibilityCondition : "has custom clauses"
    EligibilityRule }o--o{ Institution : "allowed institutions"
    EligibilityRule }o--o{ Department : "allowed departments"
    Election ||--o{ ManualEligibleVoter : "whitelists"
    User ||--o{ ManualEligibleVoter : "listed in"

    Election ||--o{ ElectionManager : "managed by"
    User ||--o{ ElectionManager : "assigned manager"
    Election ||--o{ ElectionJudge : "observed by"
    User ||--o{ ElectionJudge : "assigned judge"

    Election ||--o{ BallotParticipation : "records turnout"
    User ||--o{ BallotParticipation : "participated once"

    Election ||--o{ AnonymousVote : "stores secret ballots"
    AnonymousVote ||--o{ AnonymousVoteSelection : "contains selections"
    Candidate ||--o{ AnonymousVoteSelection : "selected in"

    User ||--o{ Notification : "receives"
    User ||--o{ AuditLog : "triggers"
    User ||--o{ BackupRecord : "creates backup"
    User ||--o{ SystemSetting : "updates setting"
```

---

## 2. Secret Ballot Isolation Boundary

Notice the intentional **zero-link architectural boundary** in the diagram above:

- **`User` -> `BallotParticipation`** records *only* that a voter participated in an `Election`, along with an opaque `receipt_code`.
- **`Election` -> `AnonymousVote` -> `AnonymousVoteSelection` -> `Candidate`** records *only* anonymous ballot choices with a UUID primary key and a 5-minute coarsened `cast_bucket`.
- There is **no foreign key, join table, shared receipt code, or audit metadata** connecting `BallotParticipation` to `AnonymousVote`.

---

## 3. Summary of Key Unique Constraints

| Table | Unique Constraint | Purpose |
|---|---|---|
| `accounts_user` | `username`, `email` | Unique user identity |
| `voters_department` | `(institution_id, code)` | Unique department code per institution |
| `voters_voterprofile` | `(institution_id, student_id)` (non-empty) | Prevent duplicate student IDs |
| `elections_election` | `slug` | Unique URL identifier |
| `elections_electionmanager` | `(election_id, user_id)` | Prevent duplicate manager assignment |
| `elections_electionjudge` | `(election_id, user_id)` | Prevent duplicate judge assignment |
| `candidates_candidate` | `(election_id, symbol)` and `(election_id, full_name)` | Prevent duplicate candidate symbols/names |
| `eligibility_manualeligiblevoter` | `(election_id, voter_id)` | Prevent duplicate manual whitelist entries |
| `voting_ballotparticipation` | `(election_id, voter_id)` | **Enforces strict one-vote-per-voter-per-election** |
| `voting_anonymousvoteselection` | `(vote_id, candidate_id)` and `(vote_id, rank)` | Prevent duplicate candidate/rank in one ballot |
