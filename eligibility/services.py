from dataclasses import dataclass, field
from accounts.models import User
from eligibility.models import EligibilityCondition, EligibilityRule, ManualEligibleVoter
from voters.models import VoterProfile


@dataclass
class EligibilityResult:
    is_eligible: bool
    reasons: list[str] = field(default_factory=list)
    passed_checks: list[str] = field(default_factory=list)

    @property
    def summary(self) -> str:
        if self.is_eligible:
            return 'Eligible to participate in this election.'
        return '; '.join(self.reasons) if self.reasons else 'Not eligible for this election.'


class EligibilityService:
    """
    Authoritative backend Eligibility Engine for VoteDin.
    Evaluates mandatory security gates plus configurable AND/OR rules,
    custom condition clauses, and manual voter lists.
    Frontend claims are never trusted.
    """

    @staticmethod
    def _get_rule(election) -> EligibilityRule | None:
        try:
            return election.eligibility_rule
        except EligibilityRule.DoesNotExist:
            return None

    @staticmethod
    def _get_profile(user) -> VoterProfile | None:
        try:
            return user.voter_profile
        except VoterProfile.DoesNotExist:
            return None

    @staticmethod
    def _match_student_id(student_id: str, patterns: list[str]) -> bool:
        sid = (student_id or '').strip().lower()
        if not sid:
            return False
        for pattern in patterns:
            pat = pattern.strip().lower()
            if pat.endswith('*'):
                if sid.startswith(pat[:-1]):
                    return True
            elif sid == pat:
                return True
        return False

    @staticmethod
    def _evaluate_custom_condition(condition: EligibilityCondition, user, profile) -> tuple[bool, str]:
        field_name = condition.field_name
        op = condition.operator
        target = (condition.value or '').strip()
        target_lower = target.lower()

        actual = ''
        if field_name == EligibilityCondition.FieldName.INSTITUTION_CODE:
            actual = profile.institution.code if (profile and profile.institution) else ''
        elif field_name == EligibilityCondition.FieldName.DEPARTMENT_CODE:
            actual = profile.department.code if (profile and profile.department) else ''
        elif field_name == EligibilityCondition.FieldName.INTAKE:
            actual = profile.intake if profile else ''
        elif field_name == EligibilityCondition.FieldName.STUDENT_ID:
            actual = profile.student_id if profile else ''
        elif field_name == EligibilityCondition.FieldName.MEMBERSHIP_STATUS:
            actual = profile.membership_status if profile else ''
        elif field_name == EligibilityCondition.FieldName.EMAIL_DOMAIN:
            actual = user.email.split('@')[-1] if '@' in (user.email or '') else ''

        actual_lower = (actual or '').strip().lower()

        if op == EligibilityCondition.Operator.EQUALS:
            matched = actual_lower == target_lower
        elif op == EligibilityCondition.Operator.NOT_EQUALS:
            matched = actual_lower != target_lower
        elif op == EligibilityCondition.Operator.STARTS_WITH:
            matched = actual_lower.startswith(target_lower)
        elif op == EligibilityCondition.Operator.CONTAINS:
            matched = target_lower in actual_lower
        elif op == EligibilityCondition.Operator.IN_LIST:
            choices = [x.strip().lower() for x in target.split(',') if x.strip()]
            matched = actual_lower in choices
        else:
            matched = False

        label = f'{condition.get_field_name_display()} {condition.get_operator_display().lower()} "{target}"'
        if matched:
            return True, f'Matched condition: {label}'
        return False, f'Failed condition: {label} (your value: "{actual or "None"}")'

    @classmethod
    def evaluate(cls, election, user) -> EligibilityResult:
        """
        Banglish Beginner Note:
        - Ei function decide kore ekjon voter kono election e vote dite parbe kina.
        - Frontend (JS/HTML) theke pathano eligibility kokhonoi trust kora jabe na;
          tai vote dewar age backend e abar eta run kora hoy.
        - Prothome mandatory gate (active account + verified identity) check hoy,
          tarpor AND/OR rule check hoy.
        """
        reasons = []
        passed = []

        # 1. Authenticated & Role check
        if not user or not user.is_authenticated:
            return EligibilityResult(False, ['Authentication required.'])

        if user.role != User.Role.VOTER:
            return EligibilityResult(
                False,
                [f'Only Voter accounts may cast ballots (your role: {user.get_role_display()}).'],
            )
        passed.append('Voter role confirmed')

        rule = cls._get_rule(election)
        profile = cls._get_profile(user)

        # 2. Mandatory Account Status & Verification Gates
        require_active = rule.require_active_account if rule else True
        if require_active:
            if not user.is_active:
                reasons.append('Account is deactivated.')
            else:
                passed.append('Account is active')

        require_verified_id = (
            (rule.require_verified_identity if rule else False)
            or election.require_verified_identity
        )
        if require_verified_id:
            if not profile or profile.identity_verification_status != VoterProfile.VerificationStatus.VERIFIED:
                current_status = profile.get_identity_verification_status_display() if profile else 'No Profile'
                reasons.append(f'Identity verification required (current status: {current_status}).')
            else:
                passed.append('Identity verified')

        if rule and rule.require_verified_email:
            if not user.is_email_verified:
                reasons.append('Verified email address is required.')
            else:
                passed.append('Email verified')

        # If baseline security gates fail, immediately deny
        if reasons:
            return EligibilityResult(False, reasons, passed)

        # If no detailed rule exists, baseline gates passing is sufficient
        if not rule:
            return EligibilityResult(True, [], passed)

        # 3. Configurable Attribute & Manual List Conditions (combined via AND / OR)
        condition_results: list[tuple[bool, str]] = []

        # Manual Voter List
        if rule.use_manual_voter_list:
            in_manual = ManualEligibleVoter.objects.filter(election=election, voter=user).exists()
            if in_manual:
                condition_results.append((True, 'Included in manually approved voter list'))
            else:
                condition_results.append((False, 'You are not in the manually selected voter list for this election.'))

        # Institutions
        allowed_institutions = list(rule.allowed_institutions.all())
        if allowed_institutions:
            allowed_inst_ids = {inst.id for inst in allowed_institutions}
            inst_names = ', '.join(inst.code for inst in allowed_institutions)
            if profile and profile.institution_id in allowed_inst_ids:
                condition_results.append((True, f'Institution matches ({profile.institution.code})'))
            else:
                condition_results.append((False, f'Restricted to institution(s): {inst_names}.'))

        # Departments
        allowed_departments = list(rule.allowed_departments.all())
        if allowed_departments:
            allowed_dept_ids = {dept.id for dept in allowed_departments}
            dept_names = ', '.join(f'{d.code}' for d in allowed_departments)
            if profile and profile.department_id in allowed_dept_ids:
                condition_results.append((True, f'Department matches ({profile.department.code})'))
            else:
                condition_results.append((False, f'Restricted to department(s): {dept_names}.'))

        # Intakes / Batches
        allowed_intakes = rule.parse_list(rule.allowed_intakes)
        if allowed_intakes:
            allowed_intakes_lower = {i.lower() for i in allowed_intakes}
            voter_intake = (profile.intake or '').strip() if profile else ''
            if voter_intake.lower() in allowed_intakes_lower:
                condition_results.append((True, f'Intake/Batch matches ({voter_intake})'))
            else:
                condition_results.append((False, f'Restricted to Intake/Batch: {", ".join(allowed_intakes)}.'))

        # Student IDs
        allowed_sids = rule.parse_list(rule.allowed_student_ids)
        if allowed_sids:
            voter_sid = profile.student_id if profile else ''
            if cls._match_student_id(voter_sid, allowed_sids):
                condition_results.append((True, f'Student ID matches ({voter_sid})'))
            else:
                condition_results.append((False, 'Your Student ID does not match the election criteria.'))

        # Membership Status
        allowed_memberships = [m.upper() for m in rule.parse_list(rule.allowed_membership_statuses)]
        if allowed_memberships:
            voter_membership = profile.membership_status.upper() if profile else ''
            if voter_membership in allowed_memberships:
                condition_results.append((True, f'Membership status matches ({voter_membership})'))
            else:
                condition_results.append(
                    (False, f'Membership status must be one of: {", ".join(allowed_memberships)}.')
                )

        # Institutional Email Domain
        allowed_domains = [d.lower().lstrip('@') for d in rule.parse_list(rule.allowed_email_domains)]
        if allowed_domains:
            user_domain = user.email.split('@')[-1].lower() if '@' in (user.email or '') else ''
            if user_domain in allowed_domains:
                condition_results.append((True, f'Email domain matches (@{user_domain})'))
            else:
                condition_results.append(
                    (False, f'Email domain must be one of: {", ".join("@" + d for d in allowed_domains)}.')
                )

        # Custom Granular Conditions
        for cond in rule.custom_conditions.all():
            condition_results.append(cls._evaluate_custom_condition(cond, user, profile))

        # If no attribute conditions were configured, voter passes via security gates
        if not condition_results:
            return EligibilityResult(True, [], passed)

        if rule.logic_operator == EligibilityRule.LogicOperator.OR:
            any_passed = any(ok for ok, _ in condition_results)
            for ok, msg in condition_results:
                if ok:
                    passed.append(msg)
            if any_passed:
                return EligibilityResult(True, [], passed)
            fail_msgs = [msg for ok, msg in condition_results if not ok]
            return EligibilityResult(
                False,
                ['None of the OR eligibility conditions were met: ' + ' | '.join(fail_msgs)],
                passed,
            )
        else:
            # AND logic: every configured condition must pass
            fail_msgs = []
            for ok, msg in condition_results:
                if ok:
                    passed.append(msg)
                else:
                    fail_msgs.append(msg)
            if not fail_msgs:
                return EligibilityResult(True, [], passed)
            return EligibilityResult(False, fail_msgs, passed)

    @classmethod
    def get_eligible_voters(cls, election) -> list[User]:
        voters = (
            User.objects.filter(role=User.Role.VOTER)
            .select_related('voter_profile', 'voter_profile__institution', 'voter_profile__department')
        )
        eligible = []
        for voter in voters:
            if cls.evaluate(election, voter).is_eligible:
                eligible.append(voter)
        return eligible

    @classmethod
    def count_eligible_voters(cls, election) -> int:
        return len(cls.get_eligible_voters(election))
