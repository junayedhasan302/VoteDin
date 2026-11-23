import json
import secrets
import string
from datetime import timedelta
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from audit.models import BackupRecord
from audit.services import BackupService, log_audit
from candidates.models import Candidate
from elections.models import Election, ElectionJudge, ElectionManager
from eligibility.models import EligibilityRule, ManualEligibleVoter
from notifications.models import Notification
from notifications.services import notify_user
from voters.models import Department, Institution, VoterProfile
from voting.models import AnonymousVote, BallotParticipation
from voting.services import VotingService


def _generate_demo_password(prefix: str = 'Vd') -> str:
    alphabet = string.ascii_letters + string.digits
    token = ''.join(secrets.choice(alphabet) for _ in range(10))
    return f'{prefix}#{token}9'


class Command(BaseCommand):
    help = 'Seeds repeatable realistic academic demo data for VoteDin and writes temporary credentials to gitignored demo_credentials.txt.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Clear existing domain records before reseeding demo data.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['reset']:
            self.stdout.write(self.style.WARNING('Resetting existing VoteDin demo data...'))
            AnonymousVote.objects.all().delete()
            BallotParticipation.objects.all().delete()
            ManualEligibleVoter.objects.all().delete()
            EligibilityRule.objects.all().delete()
            Candidate.objects.all().delete()
            ElectionManager.objects.all().delete()
            ElectionJudge.objects.all().delete()
            Election.objects.all().delete()
            Notification.objects.all().delete()
            VoterProfile.objects.all().delete()
            User.objects.all().delete()
            Department.objects.all().delete()
            Institution.objects.all().delete()

        credentials_manifest = []

        def ensure_user(username, full_name, email, role, is_active=True, is_email_verified=True):
            pw = _generate_demo_password()
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'full_name': full_name,
                    'email': email,
                    'role': role,
                    'is_active': is_active,
                    'is_email_verified': is_email_verified,
                },
            )
            user.full_name = full_name
            user.email = email
            user.role = role
            user.is_active = is_active
            user.is_email_verified = is_email_verified
            user.set_password(pw)
            user.save()
            credentials_manifest.append({
                'role': role,
                'username': username,
                'email': email,
                'full_name': full_name,
                'password': pw,
                'active': is_active,
            })
            return user

        # 1. Institutions & Departments
        bubt, _ = Institution.objects.get_or_create(
            code='BUBT',
            defaults={'name': 'Bangladesh University of Business and Technology', 'email_domain': 'bubt.edu.bd'},
        )
        metro, _ = Institution.objects.get_or_create(
            code='METRO',
            defaults={'name': 'Dhaka Metropolitan Institute of Technology', 'email_domain': 'dmit.edu.bd'},
        )

        cse, _ = Department.objects.get_or_create(
            institution=bubt, code='CSE',
            defaults={'name': 'Computer Science & Engineering'},
        )
        eee, _ = Department.objects.get_or_create(
            institution=bubt, code='EEE',
            defaults={'name': 'Electrical & Electronic Engineering'},
        )
        bba, _ = Department.objects.get_or_create(
            institution=bubt, code='BBA',
            defaults={'name': 'Business Administration'},
        )
        metro_cs, _ = Department.objects.get_or_create(
            institution=metro, code='CS',
            defaults={'name': 'Computer Science'},
        )

        # 2. Five Roles: 1 Super Admin, 2 Admins, 2 Managers, 2 Judges
        super_admin = ensure_user('superadmin', 'Dr. Mahmudul Hasan', 'superadmin@bubt.edu.bd', User.Role.SUPER_ADMIN)
        admin1 = ensure_user('admin_rafiq', 'Prof. Rafiqul Islam', 'rafiq.admin@bubt.edu.bd', User.Role.ADMIN)
        admin2 = ensure_user('admin_nusrat', 'Nusrat Jahan', 'nusrat.admin@bubt.edu.bd', User.Role.ADMIN)
        manager1 = ensure_user('manager_tanvir', 'Tanvir Ahmed', 'tanvir.mgr@bubt.edu.bd', User.Role.MANAGER)
        manager2 = ensure_user('manager_farhana', 'Farhana Akter', 'farhana.mgr@bubt.edu.bd', User.Role.MANAGER)
        judge1 = ensure_user('judge_kamrul', 'Justice Kamrul Hasan', 'kamrul.judge@bubt.edu.bd', User.Role.JUDGE)
        judge2 = ensure_user('judge_sabina', 'Dr. Sabina Yasmin', 'sabina.judge@bubt.edu.bd', User.Role.JUDGE)

        # 3. 12 Realistic Voters covering eligible, ineligible, unverified, pending, inactive scenarios
        voter_specs = [
            # username, full_name, email, inst, dept, sid, intake, membership, verif, active, scenario_note
            ('voter_cse52_1', 'Arafat Hossain', 'arafat.cse52@bubt.edu.bd', bubt, cse, '21225103001', '52', 'ACTIVE', 'VERIFIED', True, 'CSE Intake 52 Verified (Eligible for A, B, C)'),
            ('voter_cse52_2', 'Tasnim Tabassum', 'tasnim.cse52@bubt.edu.bd', bubt, cse, '21225103002', '52', 'ACTIVE', 'VERIFIED', True, 'CSE Intake 52 Verified (Eligible for A, B, C)'),
            ('voter_cse52_3', 'Mehedi Hasan', 'mehedi.cse52@bubt.edu.bd', bubt, cse, '21225103003', '52', 'ACTIVE', 'VERIFIED', True, 'CSE Intake 52 Verified (Eligible for A, B, C)'),
            ('voter_cse52_4', 'Nadia Sultana', 'nadia.cse52@bubt.edu.bd', bubt, cse, '21225103004', '52', 'ACTIVE', 'VERIFIED', True, 'CSE Intake 52 Verified (Eligible for A, B, C)'),
            ('voter_cse51_1', 'Sajid Rahman', 'sajid.cse51@bubt.edu.bd', bubt, cse, '20215103011', '51', 'ACTIVE', 'VERIFIED', True, 'CSE Intake 51 Verified (Eligible A & B, Ineligible C)'),
            ('voter_cse51_2', 'Raisa Karim', 'raisa.cse51@bubt.edu.bd', bubt, cse, '20215103012', '51', 'ACTIVE', 'VERIFIED', True, 'CSE Intake 51 Verified (Eligible A & B, Ineligible C)'),
            ('voter_eee52_1', 'Imran Chowdhury', 'imran.eee52@bubt.edu.bd', bubt, eee, '21225204001', '52', 'ACTIVE', 'VERIFIED', True, 'EEE Intake 52 Verified (Eligible A, Ineligible B & C)'),
            ('voter_eee50_1', 'Lamia Islam', 'lamia.eee50@bubt.edu.bd', bubt, eee, '19205204015', '50', 'ACTIVE', 'VERIFIED', True, 'EEE Intake 50 Verified (Eligible A, Ineligible B & C)'),
            ('voter_bba53_1', 'Faisal Mahmud', 'faisal.bba53@bubt.edu.bd', bubt, bba, '22235301007', '53', 'ACTIVE', 'VERIFIED', True, 'BBA Intake 53 Verified (Eligible A, Ineligible B & C)'),
            ('voter_pending', 'Zarin Tasnim', 'zarin.cse52@bubt.edu.bd', bubt, cse, '21225103099', '52', 'ACTIVE', 'PENDING', True, 'CSE Intake 52 Pending Verification (Blocked until verified)'),
            ('voter_unverified', 'Rakibul Islam', 'rakib.cse52@bubt.edu.bd', bubt, cse, '21225103098', '52', 'ACTIVE', 'UNVERIFIED', True, 'Unverified Voter (Demonstrates verification workflow)'),
            ('voter_external', 'Sabbir Ahmed', 'sabbir@dmit.edu.bd', metro, metro_cs, 'M-2026-001', '52', 'ACTIVE', 'VERIFIED', True, 'External Institution Verified (Ineligible for BUBT elections)'),
            ('voter_inactive', 'Tariqul Alam', 'tariq.cse52@bubt.edu.bd', bubt, cse, '21225103097', '52', 'ACTIVE', 'VERIFIED', False, 'Deactivated Account (Blocked from signing in / voting)'),
        ]

        voters = {}
        now = timezone.now()
        for uname, fname, email, inst, dept, sid, intake, mem, verif, active, note in voter_specs:
            u = ensure_user(uname, fname, email, User.Role.VOTER, is_active=active, is_email_verified=True)
            credentials_manifest[-1]['scenario'] = note
            vp, _ = VoterProfile.objects.update_or_create(
                user=u,
                defaults={
                    'institution': inst,
                    'department': dept,
                    'student_id': sid,
                    'intake': intake,
                    'membership_status': mem,
                    'identity_verification_status': verif,
                    'verified_by': admin1 if verif == 'VERIFIED' else None,
                    'verified_at': now - timedelta(days=5) if verif == 'VERIFIED' else None,
                    'submitted_for_verification_at': now - timedelta(hours=6) if verif == 'PENDING' else None,
                    'verification_notes': 'Student ID card submitted for review.' if verif == 'PENDING' else '',
                },
            )
            voters[uname] = u

        # 4. Elections
        # Scenario A: University-Wide Active Election (Single Choice, Live Aggregated)
        elec_uni, _ = Election.objects.update_or_create(
            slug='bubt-student-council-2026',
            defaults={
                'title': 'BUBT Central Student Council Election 2026',
                'description': 'University-wide student council presidential election open to all verified active BUBT students across all departments.',
                'election_type': Election.ElectionType.UNIVERSITY,
                'start_time': now - timedelta(hours=12),
                'end_time': now + timedelta(days=3),
                'status': Election.ElectionStatus.ACTIVE,
                'voting_method': Election.VotingMethod.SINGLE_CHOICE,
                'max_choices': 1,
                'result_visibility': Election.ResultVisibility.LIVE_AGGREGATED,
                'require_verified_identity': True,
                'created_by': admin1,
            },
        )
        rule_uni, _ = EligibilityRule.objects.update_or_create(
            election=elec_uni,
            defaults={
                'logic_operator': EligibilityRule.LogicOperator.AND,
                'require_active_account': True,
                'require_verified_identity': True,
                'allowed_membership_statuses': 'ACTIVE',
                'notes': 'University-wide: Institution=BUBT, Verified Identity=True, Active Account=True.',
            },
        )
        rule_uni.allowed_institutions.set([bubt])

        # Scenario B: Department-Specific Active Election (Multiple Choice, up to 2)
        elec_cse, _ = Election.objects.update_or_create(
            slug='cse-department-committee-2026',
            defaults={
                'title': 'CSE Department Executive Committee Election 2026',
                'description': 'Select up to two representatives to serve on the Computer Science & Engineering Student Executive Committee.',
                'election_type': Election.ElectionType.DEPARTMENT,
                'start_time': now - timedelta(hours=6),
                'end_time': now + timedelta(days=2),
                'status': Election.ElectionStatus.ACTIVE,
                'voting_method': Election.VotingMethod.MULTIPLE_CHOICE,
                'max_choices': 2,
                'result_visibility': Election.ResultVisibility.HIDDEN_UNTIL_END,
                'require_verified_identity': True,
                'created_by': admin1,
            },
        )
        rule_cse, _ = EligibilityRule.objects.update_or_create(
            election=elec_cse,
            defaults={
                'logic_operator': EligibilityRule.LogicOperator.AND,
                'require_active_account': True,
                'require_verified_identity': True,
                'allowed_membership_statuses': 'ACTIVE',
                'notes': 'Department-specific: Department=CSE, Verified Identity=True, Account Active=True.',
            },
        )
        rule_cse.allowed_departments.set([cse])

        # Scenario C: Intake-Specific Active Election (Ranked Choice IRV)
        elec_cr, _ = Election.objects.update_or_create(
            slug='cse-intake-52-cr-election',
            defaults={
                'title': 'CSE Intake 52 Class Representative Election',
                'description': 'Ranked-choice (Instant-Runoff Voting) election exclusively for active verified students of CSE Intake 52.',
                'election_type': Election.ElectionType.CLASS_REP,
                'start_time': now - timedelta(hours=4),
                'end_time': now + timedelta(days=2),
                'status': Election.ElectionStatus.ACTIVE,
                'voting_method': Election.VotingMethod.RANKED_CHOICE,
                'max_choices': 1,
                'result_visibility': Election.ResultVisibility.LIVE_AGGREGATED,
                'require_verified_identity': True,
                'created_by': admin2,
            },
        )
        rule_cr, _ = EligibilityRule.objects.update_or_create(
            election=elec_cr,
            defaults={
                'logic_operator': EligibilityRule.LogicOperator.AND,
                'require_active_account': True,
                'require_verified_identity': True,
                'allowed_intakes': '52',
                'allowed_membership_statuses': 'ACTIVE',
                'notes': 'Class Rep: Department=CSE AND Intake=52 AND Student Status=ACTIVE.',
            },
        )
        rule_cr.allowed_departments.set([cse])

        # Scenario D: Upcoming Manual-List Election
        elec_upcoming, _ = Election.objects.update_or_create(
            slug='research-committee-manual-2026',
            defaults={
                'title': 'Academic Research Committee Special Poll',
                'description': 'Restricted special election limited to manually selected student delegates.',
                'election_type': Election.ElectionType.CUSTOM,
                'start_time': now + timedelta(days=2),
                'end_time': now + timedelta(days=5),
                'status': Election.ElectionStatus.PUBLISHED,
                'voting_method': Election.VotingMethod.SINGLE_CHOICE,
                'max_choices': 1,
                'result_visibility': Election.ResultVisibility.AFTER_COMPLETION,
                'require_verified_identity': True,
                'created_by': admin2,
            },
        )
        rule_up, _ = EligibilityRule.objects.update_or_create(
            election=elec_upcoming,
            defaults={
                'logic_operator': EligibilityRule.LogicOperator.AND,
                'require_active_account': True,
                'require_verified_identity': True,
                'use_manual_voter_list': True,
                'allowed_membership_statuses': 'ACTIVE',
                'notes': 'Manual whitelist only.',
            },
        )
        for uname in ('voter_cse52_1', 'voter_cse51_1', 'voter_eee52_1'):
            ManualEligibleVoter.objects.get_or_create(
                election=elec_upcoming, voter=voters[uname], defaults={'added_by': admin2}
            )

        # Scenario E: Completed Election with Published Results
        elec_done, _ = Election.objects.update_or_create(
            slug='bubt-programming-club-2025',
            defaults={
                'title': 'BUBT Programming Club President Election 2025',
                'description': 'Completed annual club presidency election with published official anonymous tallies.',
                'election_type': Election.ElectionType.CLUB,
                'start_time': now - timedelta(days=20),
                'end_time': now - timedelta(days=15),
                'status': Election.ElectionStatus.ACTIVE,  # Temporarily active to seed historical ballots cleanly
                'voting_method': Election.VotingMethod.SINGLE_CHOICE,
                'max_choices': 1,
                'result_visibility': Election.ResultVisibility.AFTER_COMPLETION,
                'results_published': True,
                'results_published_at': now - timedelta(days=14),
                'require_verified_identity': True,
                'created_by': admin1,
            },
        )
        rule_done, _ = EligibilityRule.objects.update_or_create(
            election=elec_done,
            defaults={
                'logic_operator': EligibilityRule.LogicOperator.AND,
                'require_active_account': True,
                'require_verified_identity': True,
                'allowed_membership_statuses': 'ACTIVE',
            },
        )
        rule_done.allowed_institutions.set([bubt])

        # 5. Candidates for each election
        def add_candidates(election, items):
            created_cands = []
            for idx, (name, sym, affil, desc) in enumerate(items, start=1):
                c, _ = Candidate.objects.update_or_create(
                    election=election,
                    symbol=sym,
                    defaults={
                        'full_name': name,
                        'affiliation': affil,
                        'description': desc,
                        'approval_status': Candidate.ApprovalStatus.APPROVED,
                        'display_order': idx,
                        'created_by': admin1,
                    },
                )
                created_cands.append(c)
            return created_cands

        uni_cands = add_candidates(elec_uni, [
            ('Shahriar Kabir', 'COMPASS', 'CSE — Innovation Panel', 'Focused on digital library expansion, 24/7 research lab access, and transparent student funding.'),
            ('Maliha Chowdhury', 'LANTERN', 'BBA — Unity Coalition', 'Advocating for cross-department career fairs, scholarship support, and campus mental health services.'),
            ('Ashraful Alam', 'BRIDGE', 'EEE — Progressive Front', 'Committed to laboratory modernization, club grants, and open student senate hearings.'),
        ])
        cse_cands = add_candidates(elec_cse, [
            ('Nafis Iqbal', 'BINARY', 'CSE Algorithms Lab', 'Organizing weekly ICPC training camps and peer code review clinics.'),
            ('Samira Haque', 'MATRIX', 'CSE AI Society', 'Expanding undergraduate research mentorship and GPU compute workshops.'),
            ('Rashedul Karim', 'KERNEL', 'CSE Systems Group', 'Building open-source department tooling and industry capstone partnerships.'),
            ('Tania Afrin', 'CIPHER', 'CSE Cyber Club', 'Promoting cybersecurity workshops, CTF competitions, and student hardware access.'),
        ])
        cr_cands = add_candidates(elec_cr, [
            ('Kazi Tahmid', 'CR-01', 'CSE Intake 52 — Sec A', 'Streamlining lecture notes sharing, exam coordination, and lab schedule advocacy.'),
            ('Farzana Yasmin', 'CR-02', 'CSE Intake 52 — Sec B', 'Organizing study circles, faculty feedback sessions, and project demo days.'),
            ('Rifat Jahan', 'CR-03', 'CSE Intake 52 — Sec C', 'Supporting transfer students, lab equipment readiness, and hackathon team matching.'),
        ])
        add_candidates(elec_upcoming, [
            ('Dr. Delegate Candidate A', 'RES-01', 'Applied Computing Track', 'Proposal for undergraduate thesis micro-grants.'),
            ('Dr. Delegate Candidate B', 'RES-02', 'Systems Engineering Track', 'Proposal for inter-university symposium funding.'),
        ])
        done_cands = add_candidates(elec_done, [
            ('Hasibul Islam', 'ALGO', 'ICPC Regional Finalist', 'Led 14 intra-university contests and mentored 80+ junior programmers.'),
            ('Sumaiya Akter', 'GRAPH', 'Competitive Coding Lead', 'Launched beginner C++ bootcamps and weekly problem-solving marathons.'),
            ('Noman Siddiqui', 'STACK', 'Open Source Maintainer', 'Built the club online judge archive and GitHub workshop series.'),
        ])

        # 6. Assign Managers & Judges
        ElectionManager.objects.get_or_create(election=elec_uni, user=manager1, defaults={'assigned_by': admin1})
        ElectionManager.objects.get_or_create(election=elec_cse, user=manager1, defaults={'assigned_by': admin1})
        ElectionManager.objects.get_or_create(election=elec_cr, user=manager2, defaults={'assigned_by': admin2})

        ElectionJudge.objects.get_or_create(election=elec_uni, user=judge1, defaults={'assigned_by': admin1})
        ElectionJudge.objects.get_or_create(election=elec_cse, user=judge1, defaults={'assigned_by': admin1})
        ElectionJudge.objects.get_or_create(election=elec_cr, user=judge2, defaults={'assigned_by': admin2})
        ElectionJudge.objects.get_or_create(election=elec_done, user=judge1, defaults={'assigned_by': admin1})

        # 7. Seed sample votes cleanly via VotingService (leaving voter_cse52_1 fresh for live demo voting!)
        def safe_vote(election, voter_key, c_ids=None, ranked=None):
            voter = voters[voter_key]
            if not VotingService.has_voted(election, voter):
                VotingService.cast_vote(election, voter, candidate_ids=c_ids, ranked_choices=ranked)

        # University election sample votes (leave voter_cse52_1 & voter_cse52_2 unvoted for live demo)
        safe_vote(elec_uni, 'voter_cse52_3', c_ids=[uni_cands[0].id])
        safe_vote(elec_uni, 'voter_cse52_4', c_ids=[uni_cands[1].id])
        safe_vote(elec_uni, 'voter_cse51_1', c_ids=[uni_cands[0].id])
        safe_vote(elec_uni, 'voter_eee52_1', c_ids=[uni_cands[2].id])
        safe_vote(elec_uni, 'voter_bba53_1', c_ids=[uni_cands[1].id])

        # CSE Department election sample votes (Multiple Choice)
        safe_vote(elec_cse, 'voter_cse52_3', c_ids=[cse_cands[0].id, cse_cands[1].id])
        safe_vote(elec_cse, 'voter_cse51_1', c_ids=[cse_cands[0].id, cse_cands[2].id])
        safe_vote(elec_cse, 'voter_cse51_2', c_ids=[cse_cands[1].id, cse_cands[3].id])

        # CSE Intake 52 CR election sample votes (Ranked Choice IRV)
        safe_vote(elec_cr, 'voter_cse52_3', ranked={cr_cands[0].id: 1, cr_cands[1].id: 2, cr_cands[2].id: 3})
        safe_vote(elec_cr, 'voter_cse52_4', ranked={cr_cands[2].id: 1, cr_cands[1].id: 2, cr_cands[0].id: 3})

        # Completed election sample votes (temporarily widen time window, vote, then lock completed!)
        if not BallotParticipation.objects.filter(election=elec_done).exists():
            elec_done.start_time = now - timedelta(hours=1)
            elec_done.end_time = now + timedelta(hours=1)
            elec_done.status = Election.ElectionStatus.ACTIVE
            elec_done.save(update_fields=['start_time', 'end_time', 'status'])

            safe_vote(elec_done, 'voter_cse52_1', c_ids=[done_cands[0].id])
            safe_vote(elec_done, 'voter_cse52_2', c_ids=[done_cands[0].id])
            safe_vote(elec_done, 'voter_cse52_3', c_ids=[done_cands[1].id])
            safe_vote(elec_done, 'voter_cse51_1', c_ids=[done_cands[0].id])
            safe_vote(elec_done, 'voter_eee52_1', c_ids=[done_cands[1].id])
            safe_vote(elec_done, 'voter_bba53_1', c_ids=[done_cands[2].id])

        elec_done.start_time = now - timedelta(days=20)
        elec_done.end_time = now - timedelta(days=15)
        elec_done.status = Election.ElectionStatus.COMPLETED
        elec_done.results_published = True
        elec_done.save(update_fields=['start_time', 'end_time', 'status', 'results_published'])

        # 8. Welcome Notifications
        notify_user(
            admin1,
            'Pending Identity Verification Request',
            'Voter Zarin Tasnim (21225103099) is awaiting identity review.',
            category=Notification.Category.VERIFICATION,
            link='/admin-panel/voters/?verification=PENDING',
        )
        log_audit(
            action='DEMO_DATA_SEEDED',
            summary='Initialized VoteDin academic demonstration dataset.',
            actor=super_admin,
            target_type='System',
        )

        # 9. Write temporary credentials to gitignored files
        base_dir = Path(settings.BASE_DIR)
        txt_path = base_dir / 'demo_credentials.txt'
        json_path = base_dir / 'demo_credentials.json'

        lines = [
            '======================================================================',
            'VOTEDIN — LOCAL DEMONSTRATION CREDENTIALS (GITIGNORED)',
            'Generated securely at runtime. Change passwords before any real use.',
            '======================================================================',
            '',
        ]
        for entry in credentials_manifest:
            scenario = f" | {entry.get('scenario')}" if entry.get('scenario') else ''
            active_str = '' if entry['active'] else ' [DEACTIVATED]'
            lines.append(
                f"[{entry['role']:11}] username: {entry['username']:18} | password: {entry['password']} | {entry['full_name']}{active_str}{scenario}"
            )
        txt_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        json_path.write_text(json.dumps(credentials_manifest, indent=2), encoding='utf-8')

        self.stdout.write(self.style.SUCCESS('Demo data seeded successfully!'))
        self.stdout.write(f'Temporary credentials written to: {txt_path}')
        self.stdout.write(f'Total Users: {User.objects.count()}, Elections: {Election.objects.count()}, Anonymous Ballots: {AnonymousVote.objects.count()}')
