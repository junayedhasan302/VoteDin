import shutil
import sqlite3
import tempfile
import time
from datetime import timedelta
from pathlib import Path
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from audit.services import BackupService
from candidates.models import Candidate
from elections.models import Election
from eligibility.models import EligibilityRule
from voters.models import Department, Institution, VoterProfile
from voting.models import AnonymousVote, BallotParticipation


class VoteDinExpandedSecurityAndWorkflowTests(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.pw = 'ExpandedTest#2026!'

        self.bubt = Institution.objects.create(name='BUBT Expanded', code='BUBTX', email_domain='bubt.edu.bd')
        self.cse = Department.objects.create(institution=self.bubt, name='CSE Dept', code='CSEX')

        self.super_admin = User.objects.create_user(
            username='sa_exp', email='sa_exp@bubt.edu.bd', password=self.pw,
            full_name='Super Admin Exp', role=User.Role.SUPER_ADMIN, is_email_verified=True,
        )
        self.admin = User.objects.create_user(
            username='adm_exp', email='adm_exp@bubt.edu.bd', password=self.pw,
            full_name='Admin Exp', role=User.Role.ADMIN, is_email_verified=True,
        )
        self.voter1 = self._make_voter('v_exp1', 'v_exp1@bubt.edu.bd', '2122901', '52', 'VERIFIED', True)
        self.voter2 = self._make_voter('v_exp2', 'v_exp2@bubt.edu.bd', '2122902', '52', 'VERIFIED', True)
        self.voter_susp = self._make_voter('v_susp', 'v_susp@bubt.edu.bd', '2122903', '52', 'VERIFIED', False)

    def _make_voter(self, username, email, sid, intake, verif, active):
        u = User.objects.create_user(
            username=username, email=email, password=self.pw,
            full_name=username, role=User.Role.VOTER, is_active=active, is_email_verified=True,
        )
        VoterProfile.objects.create(
            user=u, institution=self.bubt, department=self.cse,
            student_id=sid, intake=intake,
            membership_status=VoterProfile.MembershipStatus.ACTIVE,
            identity_verification_status=verif,
        )
        return u

    def test_all_roles_login_invalid_credentials_and_open_redirect_blocked(self):
        c = Client()
        # Invalid username
        r1 = c.post(reverse('accounts:login'), {'username': 'nonexistent_user', 'password': self.pw})
        self.assertEqual(r1.status_code, 200)
        self.assertFalse(r1.wsgi_request.user.is_authenticated)

        # Invalid password
        r2 = c.post(reverse('accounts:login'), {'username': 'adm_exp', 'password': 'WrongPassword!'})
        self.assertEqual(r2.status_code, 200)
        self.assertFalse(r2.wsgi_request.user.is_authenticated)

        # Open redirect blocked on login ?next=//evil.example
        r3 = c.post(f"{reverse('accounts:login')}?next=//evil.example", {'username': 'sa_exp', 'password': self.pw})
        self.assertEqual(r3.status_code, 302)
        self.assertEqual(r3.url, reverse('core:dashboard_router'))

        # Admin & Voter logins succeed
        c.post(reverse('accounts:logout'))
        self.assertEqual(c.post(reverse('accounts:login'), {'username': 'adm_exp', 'password': self.pw}).status_code, 302)
        c.post(reverse('accounts:logout'))
        self.assertEqual(c.post(reverse('accounts:login'), {'username': 'v_exp1', 'password': self.pw}).status_code, 302)

    def test_recent_accounts_ui_present_and_no_password_storage(self):
        c = Client()
        resp = c.get(reverse('accounts:login'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('vdRecentAccountsBox', html)
        self.assertIn('Recent Accounts', html)

        js_path = Path(__file__).resolve().parent.parent / 'static' / 'js' / 'votedin.js'
        js_text = js_path.read_text(encoding='utf-8')
        self.assertIn('votedin_recent_accounts_v1', js_text)
        # Ensure password value is cleared on account selection and never saved
        self.assertIn("passwordInput.value = ''", js_text)

    @override_settings(SESSION_IDLE_TIMEOUT_SECONDS=2)
    def test_session_idle_timeout_and_polling_does_not_extend_idle(self):
        c = Client()
        c.post(reverse('accounts:login'), {'username': 'v_exp1', 'password': self.pw})
        # Backdate last_activity by 5 seconds
        sess = c.session
        sess['last_activity'] = int(time.time()) - 5
        sess.save()

        # Polling endpoint returns 401 and does not keep expired session alive
        poll_resp = c.get(reverse('core:live_summary'))
        self.assertEqual(poll_resp.status_code, 401)

        # Normal request redirects to login
        dash_resp = c.get(reverse('voting:voter_dashboard'))
        self.assertEqual(dash_resp.status_code, 302)
        self.assertIn('/accounts/login/', dash_resp.url)

    def test_role_demotion_revokes_staff_and_blocks_superadmin_escalation(self):
        # Demoting Admin to Voter must strip is_staff and is_superuser
        self.assertTrue(self.admin.is_staff)
        self.admin.role = User.Role.VOTER
        self.admin.save()
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_staff)
        self.assertFalse(self.admin.is_superuser)

        # StaffUserRoleForm must not allow promoting to SUPER_ADMIN
        c = Client()
        c.force_login(self.super_admin)
        resp = c.post(reverse('accounts:user_edit', args=[self.admin.pk]), {
            'full_name': self.admin.full_name,
            'email': self.admin.email,
            'role': User.Role.SUPER_ADMIN,
            'is_active': True,
            'is_email_verified': True,
        })
        self.assertEqual(resp.status_code, 200)  # Form invalid -> re-renders with error
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, User.Role.VOTER)

    def test_duplicate_registration_and_rejection_workflow(self):
        c = Client()
        # Duplicate username/email rejected
        resp_dup = c.post(reverse('accounts:register'), {
            'username': 'v_exp1',
            'full_name': 'Dup User',
            'email': 'v_exp1@bubt.edu.bd',
            'password1': 'StrongPass#123!',
            'password2': 'StrongPass#123!',
        })
        self.assertEqual(resp_dup.status_code, 200)

        # New registration WITH Student ID goes straight to PENDING
        resp_ok = c.post(reverse('accounts:register'), {
            'username': 'v_pending_auto',
            'full_name': 'Pending Auto',
            'email': 'v_pending_auto@bubt.edu.bd',
            'institution': self.bubt.id,
            'department': self.cse.id,
            'student_id': '2122998',
            'intake': '52',
            'password1': 'StrongPass#123!',
            'password2': 'StrongPass#123!',
        })
        self.assertEqual(resp_ok.status_code, 302)
        u = User.objects.get(username='v_pending_auto')
        self.assertEqual(u.voter_profile.identity_verification_status, VoterProfile.VerificationStatus.PENDING)

        # Admin rejects with reason
        c.force_login(self.admin)
        c.post(reverse('voters:voter_verify_action', args=[u.voter_profile.pk]), {
            'decision': 'reject',
            'rejection_reason': 'Blurred ID card',
        })
        u.voter_profile.refresh_from_db()
        self.assertEqual(u.voter_profile.identity_verification_status, VoterProfile.VerificationStatus.REJECTED)
        self.assertEqual(u.voter_profile.rejection_reason, 'Blurred ID card')

    def test_protected_verification_document_access(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                doc = SimpleUploadedFile('my_id.pdf', b'%PDF-1.4 test doc', content_type='application/pdf')
                vp = self.voter1.voter_profile
                vp.verification_document = doc
                vp.save()

                doc_url = reverse('voters:verification_document', args=[vp.pk])
                raw_media_url = f'/media/{vp.verification_document.name}'

                c = Client()
                # Anonymous -> redirected to login on protected route, 403 on raw /media/verification_docs/
                self.assertEqual(c.get(doc_url).status_code, 302)
                self.assertEqual(c.get(raw_media_url).status_code, 403)

                # Different voter -> 403
                c.force_login(self.voter2)
                self.assertEqual(c.get(doc_url).status_code, 403)

                # Owner -> 200
                c.force_login(self.voter1)
                r_owner = c.get(doc_url)
                self.assertEqual(r_owner.status_code, 200)
                r_owner.close()

                # Admin -> 200
                c.force_login(self.admin)
                r_adm = c.get(doc_url)
                self.assertEqual(r_adm.status_code, 200)
                r_adm.close()

    def test_complete_end_to_end_election_lifecycle(self):
        c = Client()
        c.force_login(self.super_admin)

        # 1. Invalid election dates rejected
        local_now = timezone.localtime(self.now)
        start = (local_now + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M')
        bad_end = (local_now - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M')
        r_bad = c.post(reverse('elections:election_create'), {
            'title': 'Bad Date Election',
            'description': 'Invalid dates',
            'election_type': Election.ElectionType.DEPARTMENT,
            'start_time': start,
            'end_time': bad_end,
            'status': Election.ElectionStatus.DRAFT,
            'voting_method': Election.VotingMethod.SINGLE_CHOICE,
            'max_choices': 1,
            'result_visibility': Election.ResultVisibility.HIDDEN_UNTIL_END,
            'eligibility_preset': 'DEPARTMENT',
            'target_department': self.cse.id,
            'require_verified_identity': True,
        })
        self.assertEqual(r_bad.status_code, 200)
        self.assertFalse(Election.objects.filter(title='Bad Date Election').exists())

        # 2. Create valid draft election with DEPARTMENT preset
        good_end = (local_now + timedelta(days=2)).strftime('%Y-%m-%dT%H:%M')
        r_ok = c.post(reverse('elections:election_create'), {
            'title': 'E2E Lifecycle Election',
            'description': 'Full workflow test',
            'election_type': Election.ElectionType.DEPARTMENT,
            'start_time': start,
            'end_time': good_end,
            'status': Election.ElectionStatus.DRAFT,
            'voting_method': Election.VotingMethod.SINGLE_CHOICE,
            'max_choices': 1,
            'result_visibility': Election.ResultVisibility.HIDDEN_UNTIL_END,
            'eligibility_preset': 'DEPARTMENT',
            'target_department': self.cse.id,
            'require_verified_identity': True,
        })
        self.assertEqual(r_ok.status_code, 302)
        elec = Election.objects.get(title='E2E Lifecycle Election')
        self.assertEqual(elec.status, Election.ElectionStatus.DRAFT)

        # 3. Try opening BEFORE adding candidates -> blocked
        r_open_fail = c.post(reverse('elections:election_open', args=[elec.pk]), {'start_now': '1'})
        self.assertEqual(r_open_fail.status_code, 302)
        elec.refresh_from_db()
        self.assertEqual(elec.status, Election.ElectionStatus.DRAFT)

        # 4. Add candidates (with auto-generated symbol when blank)
        c.post(reverse('candidates:candidate_create'), {
            'election': elec.pk,
            'full_name': 'E2E Candidate One',
            'symbol': '',
            'approval_status': Candidate.ApprovalStatus.APPROVED,
            'display_order': 1,
        })
        c.post(reverse('candidates:candidate_create'), {
            'election': elec.pk,
            'full_name': 'E2E Candidate Two',
            'symbol': '',
            'approval_status': Candidate.ApprovalStatus.APPROVED,
            'display_order': 2,
        })
        c1 = Candidate.objects.get(election=elec, full_name='E2E Candidate One')
        self.assertEqual(c1.symbol, 'C-01')

        # 5. Open election now -> becomes ACTIVE
        r_open_ok = c.post(reverse('elections:election_open', args=[elec.pk]), {'start_now': '1'})
        self.assertEqual(r_open_ok.status_code, 302)
        elec.refresh_from_db()
        self.assertEqual(elec.status, Election.ElectionStatus.ACTIVE)

        # 6. Two voters cast votes through HTTP booth
        c.force_login(self.voter1)
        r_vote1 = c.post(reverse('voting:voter_cast_vote', args=[elec.slug]), {'candidate_id': c1.id})
        self.assertEqual(r_vote1.status_code, 200)
        self.assertIn('Your Ballot Has Been Recorded', r_vote1.content.decode('utf-8'))

        # Duplicate vote rejected via HTTP
        r_dup = c.post(reverse('voting:voter_cast_vote', args=[elec.slug]), {'candidate_id': c1.id})
        self.assertEqual(r_dup.status_code, 302)

        c.force_login(self.voter2)
        c.post(reverse('voting:voter_cast_vote', args=[elec.slug]), {'candidate_id': c1.id})

        # Results still hidden to voter while active
        self.assertEqual(c.get(reverse('results:election_results_detail', args=[elec.slug])).status_code, 403)

        # Voter cannot publish results
        self.assertEqual(c.post(reverse('elections:election_publish_results', args=[elec.pk])).status_code, 403)

        # 7. Super Admin closes election -> HIDDEN_UNTIL_END still stays hidden until explicitly published!
        c.force_login(self.super_admin)
        c.post(reverse('elections:election_status_action', args=[elec.pk]), {'action': 'complete'})
        elec.refresh_from_db()
        self.assertEqual(elec.status, Election.ElectionStatus.COMPLETED)

        c.force_login(self.voter1)
        self.assertEqual(c.get(reverse('results:election_results_detail', args=[elec.slug])).status_code, 403)

        # 8. Super Admin previews and publishes results
        c.force_login(self.super_admin)
        r_prev = c.get(reverse('elections:election_publish_results', args=[elec.pk]))
        self.assertEqual(r_prev.status_code, 200)
        self.assertIn('Matched (100%)', r_prev.content.decode('utf-8'))

        c.post(reverse('elections:election_publish_results', args=[elec.pk]))
        elec.refresh_from_db()
        self.assertTrue(elec.results_published)

        # 9. Voter now sees published result & accurate tally
        c.force_login(self.voter1)
        r_res = c.get(reverse('results:election_results_detail', args=[elec.slug]))
        self.assertEqual(r_res.status_code, 200)
        self.assertIn('E2E Candidate One', r_res.content.decode('utf-8'))

    def test_live_summary_and_database_management_access(self):
        c = Client()
        c.force_login(self.voter1)
        r_v = c.get(reverse('core:live_summary'))
        self.assertEqual(r_v.status_code, 200)
        data_v = r_v.json()
        self.assertEqual(data_v['role_scope'], 'voter')
        self.assertNotIn('votes_cast', data_v)
        # Voter cannot access Database & Backup page
        self.assertEqual(c.get(reverse('audit:database_management')).status_code, 403)

        c.force_login(self.super_admin)
        r_sa = c.get(reverse('core:live_summary'))
        self.assertEqual(r_sa.status_code, 200)
        self.assertEqual(r_sa.json()['role_scope'], 'staff')
        self.assertEqual(c.get(reverse('audit:database_management')).status_code, 200)

    def test_isolated_backup_and_restore_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            db_file = tmp / 'isolated_source.sqlite3'
            bak_file = tmp / 'isolated_backup.sqlite3'

            # Create initial DB with 1 row
            conn = sqlite3.connect(str(db_file))
            conn.execute('CREATE TABLE items (id INTEGER PRIMARY KEY, label TEXT);')
            conn.execute("INSERT INTO items (label) VALUES ('original_published_result');")
            conn.commit()
            conn.close()

            # Backup using sqlite3.backup()
            s = sqlite3.connect(str(db_file))
            b = sqlite3.connect(str(bak_file))
            s.backup(b)
            b.close()
            s.close()

            ok, _ = BackupService.validate_sqlite_backup(bak_file)
            self.assertTrue(ok)

            # Mutate source DB (simulating accidental corruption/deletion)
            conn2 = sqlite3.connect(str(db_file))
            conn2.execute('DELETE FROM items;')
            conn2.commit()
            conn2.close()

            # Restore from backup
            shutil.copy2(bak_file, db_file)
            conn3 = sqlite3.connect(str(db_file))
            rows = conn3.execute('SELECT label FROM items;').fetchall()
            conn3.close()
            self.assertEqual(rows, [('original_published_result',)])

    def test_tap_to_login_env_gate_and_roles(self):
        c = Client()
        # Disabled -> 403
        with override_settings(DEMO_QUICK_LOGIN=False):
            r_off = c.post(reverse('accounts:tap_login'), {'role_key': 'super_admin'})
            self.assertEqual(r_off.status_code, 403)

        # Enabled -> 302 redirect to dashboard for Super Admin, Admin, and Saved User
        with override_settings(DEMO_QUICK_LOGIN=True):
            r_sa = c.post(reverse('accounts:tap_login'), {'role_key': 'super_admin'})
            self.assertEqual(r_sa.status_code, 302)
            c.post(reverse('accounts:logout'))

            r_adm = c.post(reverse('accounts:tap_login'), {'role_key': 'admin'})
            self.assertEqual(r_adm.status_code, 302)
            c.post(reverse('accounts:logout'))

            r_saved = c.post(reverse('accounts:tap_login'), {'saved_identifier': 'v_exp1'})
            self.assertEqual(r_saved.status_code, 302)

    def test_full_crud_delete_operations_for_voter_user_election(self):
        c = Client()
        c.force_login(self.super_admin)

        # Delete voter
        vp_id = self.voter_susp.voter_profile.pk
        c.post(reverse('voters:voter_delete', args=[vp_id]))
        self.assertFalse(User.objects.filter(pk=self.voter_susp.pk).exists())

        # Delete regular user (Admin)
        c.post(reverse('accounts:user_delete', args=[self.admin.pk]))
        self.assertFalse(User.objects.filter(pk=self.admin.pk).exists())

        # Cannot delete self (Super Admin)
        c.post(reverse('accounts:user_delete', args=[self.super_admin.pk]))
        self.assertTrue(User.objects.filter(pk=self.super_admin.pk).exists())
