from django.test import SimpleTestCase

from apps.budget_requests.domain import policies
from apps.budget_requests.domain.roles import ADMIN_ROLE, CLIENT_ROLE, MANAGER_ROLE


class BudgetRequestPolicyTests(SimpleTestCase):
    def test_clients_can_create_and_only_view_their_own_requests(self):
        roles = frozenset({CLIENT_ROLE})
        self.assertTrue(policies.can_create_request(roles=roles))
        self.assertTrue(
            policies.can_view_request(roles=roles, actor_id=1, requester_id=1)
        )
        self.assertFalse(
            policies.can_view_request(roles=roles, actor_id=1, requester_id=2)
        )
        self.assertFalse(policies.can_view_all_requests(roles=roles))

    def test_managers_and_admins_can_view_all_and_decide_pending_requests(self):
        manager_roles = frozenset({MANAGER_ROLE})
        admin_roles = frozenset({ADMIN_ROLE})
        for roles in (manager_roles, admin_roles):
            with self.subTest(roles=roles):
                self.assertTrue(policies.can_view_all_requests(roles=roles))
                self.assertFalse(policies.can_create_request(roles=roles))
        self.assertTrue(policies.can_review_requests(roles=manager_roles))
        self.assertTrue(policies.can_decide_request(roles=manager_roles, status="pending"))
        self.assertFalse(policies.can_decide_request(roles=manager_roles, status="approved"))
        self.assertFalse(policies.can_review_requests(roles=admin_roles))
        self.assertTrue(policies.can_delete_request(roles=admin_roles))

    def test_clients_can_only_edit_or_withdraw_their_own_pending_requests(self):
        roles = frozenset({CLIENT_ROLE})
        self.assertTrue(
            policies.can_edit_request(
                roles=roles, actor_id=1, requester_id=1, status="pending"
            )
        )
        self.assertTrue(
            policies.can_withdraw_request(
                roles=roles, actor_id=1, requester_id=1, status="pending"
            )
        )
        self.assertFalse(
            policies.can_edit_request(
                roles=roles, actor_id=1, requester_id=2, status="pending"
            )
        )
        self.assertFalse(
            policies.can_withdraw_request(
                roles=roles, actor_id=1, requester_id=1, status="approved"
            )
        )

    def test_unassigned_user_has_no_portal_access(self):
        self.assertFalse(policies.can_access_portal(roles=frozenset()))
