from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from django.conf import settings
from django.db import close_old_connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from audit.models import AuditLog, BackupRecord
from audit.services import BackupService
from candidates.models import Candidate
from elections.models import Election, ElectionJudge, ElectionManager
from eligibility.models import EligibilityCondition, EligibilityRule, ManualEligibleVoter
from eligibility.services import EligibilityService
from results.services import ResultService
from voters.models import Department, Institution, VoterProfile
from voting.models import AnonymousVote, AnonymousVoteSelection, BallotParticipation
from voting.services import VotingError, VotingService


class VoteDinCoreTestSuite(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.pw = 'TestPass#2026!'

        # Institutions & Departments
        self.bubt = Institution.objects.create(name='BUBT Test Univ', code='BUBT', email_domain='bubt.edu.bd')
        self.other_inst = Institution.objects.create(name='Other Institute', code='OTH', email_domain='other.edu')
        self.cse = Department.objects.create(institution=self.bubt, name='Computer Science', code='CSE')
        self.eee = Department.objects.create(institution=self.bubt, name='Electrical Eng', code='EEE')

        # 5 Roles
        self.super_admin = User.objects.create_user(
            username='sa_test', email='sa@bubt.edu.bd', password=self.pw,
            full_name='Super Admin', role=User.Role.SUPER_ADMIN, is_email_verified=True,
        )
        self.admin = User.objects.create_user(
            username='adm_test', email='adm@bubt.edu.bd', password=self.pw,
            full_name='Admin User', role=User.Role.ADMIN, is_email_verified=True,
        )
        self.manager = User.objects.create_user(
            username='mgr_test', email='mgr@bubt.edu.bd', password=self.pw,
            full_name='Manager User', role=User.Role.MANAGER, is_email_verified=True,
        )
        self.judge = User.objects.create_user(
            username='jdg_test', email='jdg@bubt.edu.bd', password=self.pw,
            full_name='Judge User', role=User.Role.JUDGE, is_email_verified=True,
        )

        # Voters
        self.voter_cse52 = self._make_voter('v_cse52', 'v1@bubt.edu.bd', self.bubt, self.cse, '2122001', '52', 'VERIFIED', True)
        self.voter_cse51 = self._make_voter('v_cse51', 'v2@bubt.edu.bd', self.bubt, self.cse, '2021002', '51', 'VERIFIED', True)
        self.voter_eee52 = self._make_voter('v_eee52', 'v3@bubt.edu.bd', self.bubt, self.eee, '2122003', '52', 'VERIFIED', True)
        self.voter_unverified = self._make_voter('v_unver', 'v4@bubt.edu.bd', self.bubt, self.cse, '2122004', '52', 'UNVERIFIED', True)
        self.voter_inactive = self._make_voter('v_inact', 'v5@bubt.edu.bd', self.bubt, self.cse, '2122005', '52', 'VERIFIED', False)

        # Active Election
        self.election = Election.objects.create(
            title='CSE Intake 52 Election',
            description='Test election',
            election_type=Election.ElectionType.CLASS_REP,
            start_time=self.now - timedelta(hours=1),
            end_time=self.now + timedelta(hours=5),
            status=Election.ElectionStatus.ACTIVE,
            voting_method=Election.VotingMethod.SINGLE_CHOICE,
            result_visibility=Election.ResultVisibility.AFTER_COMPLETION,
            require_verified_identity=True,
            created_by=self.admin,
        )
        self.rule = EligibilityRule.objects.create(
            election=self.election,
            logic_operator=EligibilityRule.LogicOperator.AND,
            require_active_account=True,
            require_verified_identity=True,
            allowed_intakes='52',
            allowed_membership_statuses='ACTIVE',
        )
        self.rule.allowed_departments.set([self.cse])

        self.cand_a = Candidate.objects.create(
            election=self.election, full_name='Candidate Alpha', symbol='ALPHA',
            approval_status=Candidate.ApprovalStatus.APPROVED, created_by=self.admin,
        )
        self.cand_b = Candidate.objects.create(
            election=self.election, full_name='Candidate Beta', symbol='BETA',
            approval_status=Candidate.ApprovalStatus.APPROVED, created_by=self.admin,
        )

    def _make_voter(self, username, email, inst, dept, sid, intake, verif, active):
        user = User.objects.create_user(
            username=username, email=email, password=self.pw,
            full_name=username, role=User.Role.VOTER, is_active=active, is_email_verified=True,
        )
        VoterProfile.objects.create(
            user=user, institution=inst, department=dept, student_id=sid,
            intake=intake, membership_status=VoterProfile.MembershipStatus.ACTIVE,
            identity_verification_status=verif,
        )
        return user

    # 1. Registration, Login, Rate Limiting, Logout
    def test_voter_registration_and_unverified_initial_status(self):
        client = Client()
        resp = client.post(reverse('accounts:register'), {
            'username': 'new_student',
            'full_name': 'New Student',
            'email': 'new.student@bubt.edu.bd',
            'institution': self.bubt.id,
            'department': self.cse.id,
            'student_id': '2122999',
            'intake': '52',
            'password1': 'StrongPass#99!',
            'password2': 'StrongPass#99!',
        })
        self.assertEqual(resp.status_code, 302)
        user = User.objects.get(username='new_student')
        self.assertEqual(user.role, User.Role.VOTER)
        self.assertEqual(user.voter_profile.identity_verification_status, VoterProfile.VerificationStatus.PENDING)

        # Without Student ID -> starts as UNVERIFIED (Registered)
        resp2 = client.post(reverse('accounts:register'), {
            'username': 'new_student_noid',
            'full_name': 'New Student NoID',
            'email': 'noid@bubt.edu.bd',
            'password1': 'StrongPass#99!',
            'password2': 'StrongPass#99!',
        })
        self.assertEqual(resp2.status_code, 302)
        user2 = User.objects.get(username='new_student_noid')
        self.assertEqual(user2.voter_profile.identity_verification_status, VoterProfile.VerificationStatus.UNVERIFIED)

    def test_login_logout_and_rate_limiting(self):
        client = Client()
        # Successful login
        resp = client.post(reverse('accounts:login'), {'username': 'v_cse52', 'password': self.pw})
        self.assertEqual(resp.status_code, 302)
        # Logout
        resp = client.post(reverse('accounts:logout'))
        self.assertEqual(resp.status_code, 302)
        # Rate limiting after 5 failed attempts
        for _ in range(5):
            r = client.post(reverse('accounts:login'), {'username': 'v_cse52', 'password': 'WrongPassword1'})
            self.assertEqual(r.status_code, 200)
        blocked = client.post(reverse('accounts:login'), {'username': 'v_cse52', 'password': self.pw})
        self.assertEqual(blocked.status_code, 429)

    def test_inactive_account_cannot_login_or_vote(self):
        client = Client()
        resp = client.post(reverse('accounts:login'), {'username': 'v_inact', 'password': self.pw})
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.wsgi_request.user.is_authenticated)
        elig = EligibilityService.evaluate(self.election, self.voter_inactive)
        self.assertFalse(elig.is_eligible)
        with self.assertRaises(VotingError):
            VotingService.cast_vote(self.election, self.voter_inactive, candidate_ids=[self.cand_a.id])

    # 2. Role Permissions & Unauthorized Access
    def test_role_permissions_strict_server_enforcement(self):
        # Voter cannot access admin overview, audit logs, or settings
        c = Client()
        c.force_login(self.voter_cse52)
        self.assertEqual(c.get(reverse('elections:admin_overview')).status_code, 403)
        self.assertEqual(c.get(reverse('audit:audit_logs')).status_code, 403)
        self.assertEqual(c.get(reverse('voters:voter_list')).status_code, 403)

        # Admin cannot access Super Admin audit logs or settings
        c.force_login(self.admin)
        self.assertEqual(c.get(reverse('elections:admin_overview')).status_code, 200)
        self.assertEqual(c.get(reverse('audit:audit_logs')).status_code, 403)
        self.assertEqual(c.get(reverse('audit:system_settings')).status_code, 403)

        # Super Admin can access audit logs & settings
        c.force_login(self.super_admin)
        self.assertEqual(c.get(reverse('audit:audit_logs')).status_code, 200)
        self.assertEqual(c.get(reverse('audit:system_settings')).status_code, 200)

        # Manager cannot access unassigned election; CAN access assigned election
        c.force_login(self.manager)
        self.assertEqual(c.get(reverse('elections:election_detail', args=[self.election.pk])).status_code, 403)
        ElectionManager.objects.create(election=self.election, user=self.manager, assigned_by=self.admin)
        self.assertEqual(c.get(reverse('elections:election_detail', args=[self.election.pk])).status_code, 200)
        self.assertEqual(c.get(reverse('voters:voter_list')).status_code, 403)

        # Judge assigned to election can observe & view results, CANNOT edit election or cast vote
        ElectionJudge.objects.create(election=self.election, user=self.judge, assigned_by=self.admin)
        c.force_login(self.judge)
        self.assertEqual(c.get(reverse('elections:election_detail', args=[self.election.pk])).status_code, 200)
        self.assertEqual(c.get(reverse('elections:election_edit', args=[self.election.pk])).status_code, 403)
        self.assertEqual(c.get(reverse('voting:voter_cast_vote', args=[self.election.slug])).status_code, 403)
        with self.assertRaises(VotingError):
            VotingService.cast_vote(self.election, self.judge, candidate_ids=[self.cand_a.id])

    # 3. Account Verification Workflow
    def test_account_verification_workflow(self):
        # Voter submits verification -> PENDING
        c = Client()
        c.force_login(self.voter_unverified)
        resp = c.post(reverse('voting:voter_profile'), {
            'full_name': 'Unverified Voter',
            'institution': self.bubt.id,
            'department': self.cse.id,
            'student_id': '2122004',
            'intake': '52',
            'verification_notes': 'ID submitted',
            'submit_verification': '1',
        })
        self.assertEqual(resp.status_code, 302)
        self.voter_unverified.voter_profile.refresh_from_db()
        self.assertEqual(self.voter_unverified.voter_profile.identity_verification_status, VoterProfile.VerificationStatus.PENDING)
        # Still ineligible while PENDING
        self.assertFalse(EligibilityService.evaluate(self.election, self.voter_unverified).is_eligible)

        # Admin approves -> VERIFIED -> now eligible!
        c.force_login(self.admin)
        resp = c.post(reverse('voters:voter_verify_action', args=[self.voter_unverified.voter_profile.pk]), {'decision': 'approve'})
        self.assertEqual(resp.status_code, 302)
        self.voter_unverified.voter_profile.refresh_from_db()
        self.assertEqual(self.voter_unverified.voter_profile.identity_verification_status, VoterProfile.VerificationStatus.VERIFIED)
        self.assertTrue(EligibilityService.evaluate(self.election, self.voter_unverified).is_eligible)

    # 4. Election & Candidate CRUD + Integrity Guards
    def test_election_and_candidate_crud_and_guards(self):
        c = Client()
        c.force_login(self.admin)
        future_start = (self.now + timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        future_end = (self.now + timedelta(days=3)).strftime('%Y-%m-%dT%H:%M')
        resp = c.post(reverse('elections:election_create'), {
            'title': 'New Academic Poll',
            'description': 'CRUD verification poll',
            'election_type': Election.ElectionType.GENERAL,
            'start_time': future_start,
            'end_time': future_end,
            'status': Election.ElectionStatus.DRAFT,
            'voting_method': Election.VotingMethod.SINGLE_CHOICE,
            'max_choices': 1,
            'result_visibility': Election.ResultVisibility.AFTER_COMPLETION,
            'require_verified_identity': True,
        })
        self.assertEqual(resp.status_code, 302)
        elec = Election.objects.get(title='New Academic Poll')

        # Create candidate
        resp = c.post(reverse('candidates:candidate_create'), {
            'election': elec.pk,
            'full_name': 'Jane Doe',
            'symbol': 'STAR',
            'affiliation': 'CSE',
            'description': 'Manifesto',
            'approval_status': Candidate.ApprovalStatus.APPROVED,
            'display_order': 1,
        })
        self.assertEqual(resp.status_code, 302)
        cand = Candidate.objects.get(election=elec, symbol='STAR')

        # Duplicate symbol rejected
        resp_dup = c.post(reverse('candidates:candidate_create'), {
            'election': elec.pk,
            'full_name': 'John Smith',
            'symbol': 'STAR',
            'affiliation': 'CSE',
            'approval_status': Candidate.ApprovalStatus.APPROVED,
            'display_order': 2,
        })
        self.assertEqual(resp_dup.status_code, 200)
        self.assertEqual(Candidate.objects.filter(election=elec).count(), 1)

        # Delete candidate BEFORE voting starts succeeds
        c.post(reverse('candidates:candidate_delete', args=[cand.pk]))
        self.assertFalse(Candidate.objects.filter(pk=cand.pk).exists())

        # Delete candidate AFTER voting started fails
        c.post(reverse('candidates:candidate_delete', args=[self.cand_a.pk]))
        self.assertTrue(Candidate.objects.filter(pk=self.cand_a.pk).exists())

    # 5. Dynamic Eligibility Engine (Department, Intake, Manual, AND/OR, Custom Clauses)
    def test_eligibility_department_intake_and_or_manual(self):
        # Default rule: CSE AND Intake 52
        self.assertTrue(EligibilityService.evaluate(self.election, self.voter_cse52).is_eligible)
        self.assertFalse(EligibilityService.evaluate(self.election, self.voter_cse51).is_eligible)
        self.assertFalse(EligibilityService.evaluate(self.election, self.voter_eee52).is_eligible)
        self.assertFalse(EligibilityService.evaluate(self.election, self.voter_unverified).is_eligible)

        # Switch to OR: (Dept=CSE) OR (Intake=52) -> voter_cse51 and voter_eee52 both become eligible!
        self.rule.logic_operator = EligibilityRule.LogicOperator.OR
        self.rule.allowed_membership_statuses = ''
        self.rule.save()
        self.assertTrue(EligibilityService.evaluate(self.election, self.voter_cse51).is_eligible)
        self.assertTrue(EligibilityService.evaluate(self.election, self.voter_eee52).is_eligible)
        # Unverified still blocked by mandatory verification gate
        self.assertFalse(EligibilityService.evaluate(self.election, self.voter_unverified).is_eligible)

        # Manual voter list only
        self.rule.logic_operator = EligibilityRule.LogicOperator.AND
        self.rule.allowed_departments.clear()
        self.rule.allowed_intakes = ''
        self.rule.use_manual_voter_list = True
        self.rule.save()
        ManualEligibleVoter.objects.create(election=self.election, voter=self.voter_eee52, added_by=self.admin)
        self.assertTrue(EligibilityService.evaluate(self.election, self.voter_eee52).is_eligible)
        self.assertFalse(EligibilityService.evaluate(self.election, self.voter_cse52).is_eligible)

        # Custom condition clause
        self.rule.use_manual_voter_list = False
        self.rule.save()
        EligibilityCondition.objects.create(
            rule=self.rule,
            field_name=EligibilityCondition.FieldName.STUDENT_ID,
            operator=EligibilityCondition.Operator.STARTS_WITH,
            value='2122',
        )
        self.assertTrue(EligibilityService.evaluate(self.election, self.voter_cse52).is_eligible)
        self.assertFalse(EligibilityService.evaluate(self.election, self.voter_cse51).is_eligible)

    # 6. Election Timing & Status Enforcement
    def test_election_timing_and_paused_restrictions(self):
        # Before start
        upcoming = Election.objects.create(
            title='Upcoming Poll', description='Future',
            start_time=self.now + timedelta(hours=2), end_time=self.now + timedelta(hours=5),
            status=Election.ElectionStatus.PUBLISHED, created_by=self.admin,
        )
        cand = Candidate.objects.create(election=upcoming, full_name='C1', symbol='S1')
        with self.assertRaises(VotingError):
            VotingService.cast_vote(upcoming, self.voter_cse52, candidate_ids=[cand.id])

        # After end
        ended = Election.objects.create(
            title='Ended Poll', description='Past',
            start_time=self.now - timedelta(hours=5), end_time=self.now - timedelta(hours=1),
            status=Election.ElectionStatus.ACTIVE, created_by=self.admin,
        )
        cand2 = Candidate.objects.create(election=ended, full_name='C2', symbol='S2')
        with self.assertRaises(VotingError):
            VotingService.cast_vote(ended, self.voter_cse52, candidate_ids=[cand2.id])

        # Paused
        self.election.status = Election.ElectionStatus.PAUSED
        self.election.save()
        with self.assertRaises(VotingError):
            VotingService.cast_vote(self.election, self.voter_cse52, candidate_ids=[self.cand_a.id])

    # 7. Voting Engine, Duplicate Prevention & Secret Ballot Separation
    def test_vote_submission_duplicate_rejection_and_secret_ballot_separation(self):
        participation = VotingService.cast_vote(self.election, self.voter_cse52, candidate_ids=[self.cand_a.id])
        self.assertTrue(participation.receipt_code.startswith('VD-'))

        # Duplicate vote MUST be rejected
        with self.assertRaises(VotingError):
            VotingService.cast_vote(self.election, self.voter_cse52, candidate_ids=[self.cand_b.id])

        # Secret ballot separation verification on schema & records
        anon_fields = {f.name for f in AnonymousVote._meta.get_fields()}
        self.assertNotIn('voter', anon_fields)
        self.assertNotIn('user', anon_fields)
        self.assertNotIn('receipt_code', anon_fields)
        self.assertNotIn('participation', anon_fields)

        part_fields = {f.name for f in BallotParticipation._meta.get_fields()}
        self.assertNotIn('candidate', part_fields)
        self.assertNotIn('vote', part_fields)
        self.assertNotIn('anonymous_vote', part_fields)

        # Audit log must never contain candidate selection
        audit_entry = AuditLog.objects.filter(action='BALLOT_PARTICIPATION_RECORDED').first()
        self.assertIsNotNone(audit_entry)
        self.assertNotIn('candidate_id', audit_entry.metadata)
        self.assertNotIn('Candidate Alpha', audit_entry.summary)

    # 8. Ranked Choice IRV Counting & Multiple Choice Results + Exports
    def test_ranked_choice_irv_calculation_and_exports(self):
        irv_elec = Election.objects.create(
            title='IRV Test Election', description='Ranked choice',
            start_time=self.now - timedelta(hours=1), end_time=self.now + timedelta(hours=2),
            status=Election.ElectionStatus.ACTIVE,
            voting_method=Election.VotingMethod.RANKED_CHOICE,
            result_visibility=Election.ResultVisibility.LIVE_AGGREGATED,
            created_by=self.admin,
        )
        EligibilityRule.objects.create(election=irv_elec, require_verified_identity=True)
        c1 = Candidate.objects.create(election=irv_elec, full_name='Alice', symbol='A1')
        c2 = Candidate.objects.create(election=irv_elec, full_name='Bob', symbol='B1')
        c3 = Candidate.objects.create(election=irv_elec, full_name='Charlie', symbol='C1')

        v4 = self._make_voter('v_irv4', 'v_irv4@bubt.edu.bd', self.bubt, self.cse, '9001', '52', 'VERIFIED', True)
        v5 = self._make_voter('v_irv5', 'v_irv5@bubt.edu.bd', self.bubt, self.cse, '9002', '52', 'VERIFIED', True)

        # 5 ballots:
        # Round 1: Alice=2, Bob=2, Charlie=1 -> Charlie eliminated, Charlie's ballot transfers to Bob -> Bob wins 3-2!
        VotingService.cast_vote(irv_elec, self.voter_cse52, ranked_choices={c1.id: 1, c2.id: 2})
        VotingService.cast_vote(irv_elec, self.voter_cse51, ranked_choices={c1.id: 1, c3.id: 2})
        VotingService.cast_vote(irv_elec, self.voter_eee52, ranked_choices={c2.id: 1, c1.id: 2})
        VotingService.cast_vote(irv_elec, v4, ranked_choices={c2.id: 1, c3.id: 2})
        VotingService.cast_vote(irv_elec, v5, ranked_choices={c3.id: 1, c2.id: 2, c1.id: 3})

        res = ResultService.calculate_election_results(irv_elec)
        self.assertEqual(res['total_ballots'], 5)
        self.assertEqual(len(res['irv_rounds']), 2)
        self.assertEqual(len(res['winners']), 1)
        self.assertEqual(res['winners'][0]['full_name'], 'Bob')
        self.assertFalse(res['is_tie'])

        # CSV & PDF exports
        csv_text = ResultService.export_results_csv(irv_elec)
        self.assertIn('IRV Test Election', csv_text)
        self.assertIn('Bob', csv_text)
        self.assertNotIn('v_cse52', csv_text)

        pdf_bytes = ResultService.export_results_pdf(irv_elec)
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))

    # 9. Result Visibility Enforcement
    def test_result_visibility_rules(self):
        c = Client()
        c.force_login(self.voter_cse52)
        # AFTER_COMPLETION while active -> 403 for voter
        self.assertEqual(c.get(reverse('results:election_results_detail', args=[self.election.slug])).status_code, 403)

        # Complete + Publish -> 200 for voter
        self.election.status = Election.ElectionStatus.COMPLETED
        self.election.results_published = True
        self.election.save()
        self.assertEqual(c.get(reverse('results:election_results_detail', args=[self.election.slug])).status_code, 200)

        # Voter still cannot export CSV/PDF admin reports
        self.assertEqual(c.get(reverse('results:export_csv', args=[self.election.slug])).status_code, 403)
        self.assertEqual(c.get(reverse('results:export_pdf', args=[self.election.slug])).status_code, 403)

    # 10. Theme & Language Persistence
    def test_theme_and_language_persistence(self):
        c = Client()
        c.force_login(self.voter_cse52)
        c.post(reverse('core:set_theme'), {'theme': 'light'})
        c.post(reverse('core:set_language'), {'lang': 'bn'})
        self.voter_cse52.refresh_from_db()
        self.assertEqual(self.voter_cse52.preferred_theme, 'light')
        self.assertEqual(self.voter_cse52.preferred_language, 'bn')

    # 11. Database Backup Creation & Validation
    def test_backup_creation_and_validation(self):
        # Ensure we test against an actual SQLite file backup using a temp SQLite DB if in-memory
        import sqlite3
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            src_db = Path(tmpdir) / 'test_source.sqlite3'
            conn = sqlite3.connect(str(src_db))
            conn.execute('CREATE TABLE sample (id INTEGER PRIMARY KEY, val TEXT);')
            conn.execute("INSERT INTO sample (val) VALUES ('votedin');")
            conn.commit()
            conn.close()

            backup_dir = Path(tmpdir) / 'backups'
            with override_settings(
                BACKUP_DIR=backup_dir,
                DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': src_db}},
            ):
                # BackupService reads settings.DATABASES['default']['NAME'] for sqlite3.backup
                is_valid_before, _ = BackupService.validate_sqlite_backup(src_db)
                self.assertTrue(is_valid_before)

                # Test direct sqlite online copy + validation
                dest_path = backup_dir / 'test_backup.sqlite3'
                backup_dir.mkdir(parents=True, exist_ok=True)
                s = sqlite3.connect(str(src_db))
                d = sqlite3.connect(str(dest_path))
                s.backup(d)
                d.close()
                s.close()
                ok, msg = BackupService.validate_sqlite_backup(dest_path)
                self.assertTrue(ok, msg)
                self.assertEqual(len(BackupService._compute_sha256(dest_path)), 64)


class ConcurrentVotePreventionTest(TransactionTestCase):
    """
    Verifies concurrent ballot submissions by the same voter are rejected
    by the database UniqueConstraint inside VotingService.cast_vote().
    """

    def test_concurrent_double_vote_only_one_succeeds(self):
        now = timezone.now()
        voter = User.objects.create_user(
            username='conc_voter', email='conc@bubt.edu.bd', password='StrongPass#123',
            full_name='Concurrent Voter', role=User.Role.VOTER, is_active=True,
        )
        VoterProfile.objects.create(
            user=voter,
            membership_status=VoterProfile.MembershipStatus.ACTIVE,
            identity_verification_status=VoterProfile.VerificationStatus.VERIFIED,
        )
        election = Election.objects.create(
            title='Concurrency Poll', description='Test',
            start_time=now - timedelta(hours=1), end_time=now + timedelta(hours=1),
            status=Election.ElectionStatus.ACTIVE,
            voting_method=Election.VotingMethod.SINGLE_CHOICE,
        )
        EligibilityRule.objects.create(election=election, require_verified_identity=True)
        cand = Candidate.objects.create(election=election, full_name='Solo Cand', symbol='S01')

        def attempt_vote(_):
            close_old_connections()
            try:
                VotingService.cast_vote(election, voter, candidate_ids=[cand.id])
                return 'SUCCESS'
            except Exception:
                return 'REJECTED'
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(attempt_vote, range(4)))

        self.assertEqual(outcomes.count('SUCCESS'), 1)
        self.assertEqual(outcomes.count('REJECTED'), 3)
        self.assertEqual(BallotParticipation.objects.filter(election=election, voter=voter).count(), 1)
        self.assertEqual(AnonymousVote.objects.filter(election=election).count(), 1)
