import csv
import io
from collections import defaultdict
from django.db.models import Count
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from candidates.models import Candidate
from elections.models import Election
from eligibility.services import EligibilityService
from voting.models import AnonymousVote, AnonymousVoteSelection, BallotParticipation


class ResultService:
    """
    Computes aggregated election results strictly from anonymous ballots.
    Supports Single Choice, Multiple Choice, and full Instant-Runoff Voting (IRV)
    for Ranked Choice elections.
    """

    @classmethod
    def calculate_election_results(cls, election: Election) -> dict:
        """
        Banglish Beginner Note:
        - Result sobsomoy AnonymousVote & AnonymousVoteSelection table theke count hoy,
          BallotParticipation theke noy — jaate secret ballot maintain thake.
        - `turnout_rate` calculate korar age `eligible_count > 0` check kora hoyeche,
          na hole ZeroDivisionError hoye site crash korto (beginner der common bhul!).
        """
        candidates = list(
            Candidate.objects.filter(
                election=election,
                approval_status=Candidate.ApprovalStatus.APPROVED,
            ).order_by('display_order', 'full_name')
        )
        total_ballots = AnonymousVote.objects.filter(election=election).count()
        participation_count = BallotParticipation.objects.filter(election=election).count()
        eligible_count = EligibilityService.count_eligible_voters(election)
        turnout_rate = round((participation_count / eligible_count) * 100, 2) if eligible_count > 0 else 0.0

        if election.voting_method == Election.VotingMethod.RANKED_CHOICE:
            return cls._calculate_irv_results(
                election, candidates, total_ballots, participation_count, eligible_count, turnout_rate
            )

        # Single Choice & Multiple Choice tally
        counts_qs = (
            AnonymousVoteSelection.objects.filter(vote__election=election)
            .values('candidate_id')
            .annotate(total=Count('id'))
        )
        count_map = {row['candidate_id']: row['total'] for row in counts_qs}
        total_selections = sum(count_map.values())

        rows = []
        for cand in candidates:
            votes = count_map.get(cand.id, 0)
            pct_ballots = round((votes / total_ballots) * 100, 2) if total_ballots > 0 else 0.0
            pct_selections = round((votes / total_selections) * 100, 2) if total_selections > 0 else 0.0
            rows.append({
                'candidate': cand,
                'candidate_id': cand.id,
                'full_name': cand.full_name,
                'symbol': cand.symbol,
                'affiliation': cand.affiliation,
                'votes': votes,
                'percentage': pct_ballots if election.voting_method == Election.VotingMethod.SINGLE_CHOICE else pct_selections,
                'ballot_percentage': pct_ballots,
            })

        rows.sort(key=lambda r: (-r['votes'], r['full_name']))

        winners = []
        is_tie = False
        if rows and rows[0]['votes'] > 0:
            top_votes = rows[0]['votes']
            winners = [r for r in rows if r['votes'] == top_votes]
            is_tie = len(winners) > 1

        return {
            'election': election,
            'voting_method': election.voting_method,
            'voting_method_display': election.get_voting_method_display(),
            'total_ballots': total_ballots,
            'participation_count': participation_count,
            'eligible_voters': eligible_count,
            'turnout_rate': turnout_rate,
            'total_selections': total_selections,
            'candidate_results': rows,
            'winners': winners,
            'is_tie': is_tie,
            'irv_rounds': [],
            'counting_method_note': (
                'Plurality tally of anonymous ballots.'
                if election.voting_method == Election.VotingMethod.SINGLE_CHOICE
                else f'Multiple-choice approval tally (up to {election.max_choices} selections per ballot).'
            ),
        }

    @classmethod
    def _calculate_irv_results(
        cls,
        election: Election,
        candidates: list[Candidate],
        total_ballots: int,
        participation_count: int,
        eligible_count: int,
        turnout_rate: float,
    ) -> dict:
        """
        Instant-Runoff Voting (IRV) Counting Algorithm:
        1. Each anonymous ballot is an ordered list of preferred candidate IDs (rank 1..N).
        2. In each round, count each active ballot for its highest-ranked remaining candidate.
        3. If a candidate holds > 50% of active (non-exhausted) ballots, declare that candidate winner.
        4. If all remaining candidates are tied, stop and declare a tie.
        5. Otherwise eliminate the candidate(s) with the minimum vote count and redistribute their ballots.
        """
        cand_map = {c.id: c for c in candidates}
        active_ids = set(cand_map.keys())

        # Load anonymous ballots as ordered preference lists
        selections_by_vote = defaultdict(list)
        all_selections = (
            AnonymousVoteSelection.objects.filter(vote__election=election)
            .order_by('vote_id', 'rank')
            .values_list('vote_id', 'candidate_id', 'rank')
        )
        for vote_id, cand_id, _rank in all_selections:
            if cand_id in cand_map:
                selections_by_vote[vote_id].append(cand_id)

        ballots = list(selections_by_vote.values())
        irv_rounds = []
        winners = []
        is_tie = False
        first_round_counts = {cid: 0 for cid in active_ids}
        final_counts = {cid: 0 for cid in active_ids}

        round_num = 1
        while active_ids and ballots:
            counts = {cid: 0 for cid in active_ids}
            exhausted = 0
            for prefs in ballots:
                chosen = next((cid for cid in prefs if cid in active_ids), None)
                if chosen is not None:
                    counts[chosen] += 1
                else:
                    exhausted += 1

            active_ballots = sum(counts.values())
            if round_num == 1:
                first_round_counts = dict(counts)
            final_counts = dict(counts)

            round_entries = []
            for cid, cnt in sorted(counts.items(), key=lambda x: (-x[1], cand_map[x[0]].full_name)):
                pct = round((cnt / active_ballots) * 100, 2) if active_ballots > 0 else 0.0
                round_entries.append({
                    'candidate_id': cid,
                    'full_name': cand_map[cid].full_name,
                    'symbol': cand_map[cid].symbol,
                    'votes': cnt,
                    'percentage': pct,
                })

            eliminated_names = []
            winner_found = None

            if active_ballots == 0:
                irv_rounds.append({
                    'round': round_num,
                    'active_ballots': 0,
                    'exhausted_ballots': exhausted,
                    'entries': round_entries,
                    'eliminated': [],
                    'note': 'All ballots exhausted.',
                })
                break

            # Majority threshold: strictly greater than 50% of active ballots
            top_cid, top_votes = max(counts.items(), key=lambda x: x[1])
            if top_votes > active_ballots / 2:
                winner_found = top_cid
                irv_rounds.append({
                    'round': round_num,
                    'active_ballots': active_ballots,
                    'exhausted_ballots': exhausted,
                    'entries': round_entries,
                    'eliminated': [],
                    'note': f'{cand_map[top_cid].full_name} reached majority ({top_votes}/{active_ballots}).',
                })
                winners = [{
                    'candidate': cand_map[top_cid],
                    'candidate_id': top_cid,
                    'full_name': cand_map[top_cid].full_name,
                    'symbol': cand_map[top_cid].symbol,
                    'affiliation': cand_map[top_cid].affiliation,
                    'votes': top_votes,
                    'percentage': round((top_votes / active_ballots) * 100, 2),
                }]
                break

            if len(active_ids) == 1:
                only_cid = next(iter(active_ids))
                irv_rounds.append({
                    'round': round_num,
                    'active_ballots': active_ballots,
                    'exhausted_ballots': exhausted,
                    'entries': round_entries,
                    'eliminated': [],
                    'note': f'{cand_map[only_cid].full_name} is the last remaining candidate.',
                })
                winners = [{
                    'candidate': cand_map[only_cid],
                    'candidate_id': only_cid,
                    'full_name': cand_map[only_cid].full_name,
                    'symbol': cand_map[only_cid].symbol,
                    'affiliation': cand_map[only_cid].affiliation,
                    'votes': counts[only_cid],
                    'percentage': 100.0,
                }]
                break

            min_votes = min(counts.values())
            max_votes = max(counts.values())
            if min_votes == max_votes:
                # Perfect tie among all remaining candidates
                is_tie = True
                irv_rounds.append({
                    'round': round_num,
                    'active_ballots': active_ballots,
                    'exhausted_ballots': exhausted,
                    'entries': round_entries,
                    'eliminated': [],
                    'note': 'All remaining candidates are tied.',
                })
                winners = [
                    {
                        'candidate': cand_map[cid],
                        'candidate_id': cid,
                        'full_name': cand_map[cid].full_name,
                        'symbol': cand_map[cid].symbol,
                        'affiliation': cand_map[cid].affiliation,
                        'votes': counts[cid],
                        'percentage': round((counts[cid] / active_ballots) * 100, 2),
                    }
                    for cid in sorted(active_ids, key=lambda c: cand_map[c].full_name)
                ]
                break

            to_eliminate = [cid for cid, cnt in counts.items() if cnt == min_votes]
            eliminated_names = [cand_map[cid].full_name for cid in to_eliminate]
            irv_rounds.append({
                'round': round_num,
                'active_ballots': active_ballots,
                'exhausted_ballots': exhausted,
                'entries': round_entries,
                'eliminated': eliminated_names,
                'note': f'Eliminated lowest-ranked candidate(s): {", ".join(eliminated_names)}.',
            })
            for cid in to_eliminate:
                active_ids.discard(cid)
            round_num += 1

        # Build summary candidate rows (showing final round & first-choice votes)
        rows = []
        winner_ids = {w['candidate_id'] for w in winners}
        for cand in candidates:
            r1 = first_round_counts.get(cand.id, 0)
            final_v = final_counts.get(cand.id, r1)
            pct = round((r1 / total_ballots) * 100, 2) if total_ballots > 0 else 0.0
            rows.append({
                'candidate': cand,
                'candidate_id': cand.id,
                'full_name': cand.full_name,
                'symbol': cand.symbol,
                'affiliation': cand.affiliation,
                'votes': final_v if cand.id in final_counts else r1,
                'first_choice_votes': r1,
                'percentage': pct,
                'ballot_percentage': pct,
                'is_winner': cand.id in winner_ids,
            })
        rows.sort(key=lambda r: (0 if r['is_winner'] else 1, -r['votes'], -r['first_choice_votes'], r['full_name']))

        return {
            'election': election,
            'voting_method': election.voting_method,
            'voting_method_display': election.get_voting_method_display(),
            'total_ballots': total_ballots,
            'participation_count': participation_count,
            'eligible_voters': eligible_count,
            'turnout_rate': turnout_rate,
            'total_selections': total_ballots,
            'candidate_results': rows,
            'winners': winners,
            'is_tie': is_tie,
            'irv_rounds': irv_rounds,
            'counting_method_note': 'Instant-Runoff Voting (IRV): candidates with fewest votes are eliminated round-by-round until a candidate achieves >50% of active ballots.',
        }

    @classmethod
    def export_results_csv(cls, election: Election) -> str:
        data = cls.calculate_election_results(election)
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(['VoteDin Official Election Results Export'])
        writer.writerow(['Election Title', election.title])
        writer.writerow(['Election Type', election.get_election_type_display()])
        writer.writerow(['Voting Method', data['voting_method_display']])
        writer.writerow(['Status', election.effective_status_display])
        writer.writerow(['Eligible Voters', data['eligible_voters']])
        writer.writerow(['Total Ballots Cast', data['total_ballots']])
        writer.writerow(['Participation Rate (%)', data['turnout_rate']])
        writer.writerow(['Exported At', timezone.localtime().strftime('%Y-%m-%d %H:%M:%S')])
        writer.writerow([])
        writer.writerow(['Rank', 'Candidate Name', 'Symbol', 'Affiliation', 'Votes', 'Share (%)'])
        for idx, row in enumerate(data['candidate_results'], start=1):
            writer.writerow([
                idx,
                row['full_name'],
                row['symbol'],
                row['affiliation'],
                row['votes'],
                row['percentage'],
            ])
        if data['irv_rounds']:
            writer.writerow([])
            writer.writerow(['Instant-Runoff Voting (IRV) Round Breakdown'])
            writer.writerow(['Round', 'Candidate', 'Votes', 'Active Share (%)', 'Exhausted Ballots', 'Note'])
            for rnd in data['irv_rounds']:
                for entry in rnd['entries']:
                    writer.writerow([
                        rnd['round'],
                        entry['full_name'],
                        entry['votes'],
                        entry['percentage'],
                        rnd['exhausted_ballots'],
                        rnd['note'],
                    ])
        return buffer.getvalue()

    @classmethod
    def export_results_pdf(cls, election: Election) -> bytes:
        data = cls.calculate_election_results(election)
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'VoteDinTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#071426'),
            spaceAfter=4,
        )
        subtitle_style = ParagraphStyle(
            'VoteDinSubtitle',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#164B9B'),
            spaceAfter=12,
        )
        section_style = ParagraphStyle(
            'VoteDinSection',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=colors.HexColor('#0B1F3A'),
            spaceBefore=12,
            spaceAfter=6,
        )

        story = [
            Paragraph('VoteDin — Official Election Report', title_style),
            Paragraph(f'{election.title} ({election.get_election_type_display()})', subtitle_style),
        ]

        # Summary metadata table
        winner_text = 'No ballots cast yet'
        if data['winners']:
            names = ', '.join(w['full_name'] for w in data['winners'])
            winner_text = f'TIE: {names}' if data['is_tie'] else names

        meta_rows = [
            ['Election Status', election.effective_status_display, 'Voting Method', data['voting_method_display']],
            ['Start Time', timezone.localtime(election.start_time).strftime('%Y-%m-%d %H:%M'),
             'End Time', timezone.localtime(election.end_time).strftime('%Y-%m-%d %H:%M')],
            ['Eligible Voters', str(data['eligible_voters']), 'Ballots Cast', str(data['total_ballots'])],
            ['Turnout Rate', f"{data['turnout_rate']}%", 'Winner / Outcome', winner_text],
        ]
        meta_table = Table(meta_rows, colWidths=[34 * mm, 53 * mm, 34 * mm, 53 * mm])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#EEF2F7')),
            ('BACKGROUND', (2, 0), (2, -1), colors.HexColor('#EEF2F7')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#071426')),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 8))

        story.append(Paragraph('Candidate Results (Aggregated Anonymous Tallies)', section_style))
        cand_rows = [['#', 'Candidate', 'Symbol', 'Affiliation', 'Votes', 'Share (%)']]
        for idx, row in enumerate(data['candidate_results'], start=1):
            cand_rows.append([
                str(idx),
                row['full_name'],
                row['symbol'],
                row['affiliation'] or '-',
                str(row['votes']),
                f"{row['percentage']}%",
            ])
        cand_table = Table(cand_rows, colWidths=[10 * mm, 54 * mm, 28 * mm, 42 * mm, 18 * mm, 22 * mm])
        cand_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0B1F3A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('ALIGN', (4, 0), (5, -1), 'RIGHT'),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(cand_table)

        if data['irv_rounds']:
            story.append(Spacer(1, 8))
            story.append(Paragraph('Instant-Runoff Voting (IRV) Round-by-Round Breakdown', section_style))
            for rnd in data['irv_rounds']:
                story.append(Paragraph(
                    f"<b>Round {rnd['round']}</b> — Active Ballots: {rnd['active_ballots']}, "
                    f"Exhausted: {rnd['exhausted_ballots']}. {rnd['note']}",
                    styles['Normal'],
                ))
                r_rows = [['Candidate', 'Symbol', 'Votes', 'Active Share (%)']]
                for entry in rnd['entries']:
                    r_rows.append([entry['full_name'], entry['symbol'], str(entry['votes']), f"{entry['percentage']}%"])
                rt = Table(r_rows, colWidths=[68 * mm, 42 * mm, 30 * mm, 34 * mm])
                rt.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#164B9B')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 8.5),
                    ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#CBD5E1')),
                    ('PADDING', (0, 0), (-1, -1), 4),
                ]))
                story.append(rt)
                story.append(Spacer(1, 4))

        story.append(Spacer(1, 12))
        story.append(Paragraph(
            f"<i>Generated by VoteDin on {timezone.localtime().strftime('%Y-%m-%d %H:%M:%S')}. "
            'Privacy Notice: This report contains strictly aggregated anonymous ballot tallies; '
            'no individual voter selections are stored or linked to voter identities.</i>',
            styles['Normal'],
        ))

        doc.build(story)
        return buffer.getvalue()
