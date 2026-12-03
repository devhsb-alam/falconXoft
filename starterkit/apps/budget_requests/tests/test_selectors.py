from decimal import Decimal

from django.test import TestCase

from apps.budget_requests.domain.models import BudgetRequest
from apps.budget_requests.selectors.requests import budget_request_list, budget_request_totals
from apps.budget_requests.selectors.roles import has_portal_access, roles_for_user
from apps.budget_requests.tests.factories import make_client, make_manager


class BudgetRequestSelectorTests(TestCase):
    def setUp(self):
        self.client_user = make_client()
        self.other_client = make_client("other-client")
        self.manager = make_manager()
        self.own_request = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Client project",
            justification="Project work",
            requested_amount=Decimal("1250.00"),
        )
        self.other_request = BudgetRequest.objects.create(
            requester=self.other_client,
            project_name="Other project",
            justification="Another project",
            requested_amount=Decimal("750.00"),
            status=BudgetRequest.Status.APPROVED,
        )

    def test_request_list_filters_owner_and_status(self):
        self.assertEqual(
            list(budget_request_list(requester_id=self.client_user.pk)),
            [self.own_request],
        )
        self.assertEqual(
            list(budget_request_list(status=BudgetRequest.Status.APPROVED)),
            [self.other_request],
        )

    def test_role_selector_returns_budget_group_memberships(self):
        self.assertEqual(roles_for_user(self.manager), frozenset({"Manager"}))
        self.assertTrue(has_portal_access(self.manager))

    def test_financial_totals_include_status_subtotals_and_total(self):
        self.assertEqual(
            budget_request_totals(),
            {
                "pending": Decimal("1250.00"),
                "approved": Decimal("750.00"),
                "rejected": Decimal("0"),
                "total": Decimal("2000.00"),
            },
        )
