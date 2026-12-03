from decimal import Decimal

from django.core.exceptions import PermissionDenied
from django.test import TestCase

from apps.budget_requests.domain.models import BudgetRequest
from apps.budget_requests.dto.requests import BudgetRequestInputDTO, DecisionInputDTO
from apps.budget_requests.services.requests import (
    create_budget_request,
    delete_budget_request,
    decide_budget_request,
    get_request_detail_page,
    get_request_list_page,
    update_budget_request,
    withdraw_budget_request,
)
from apps.budget_requests.tests.factories import make_admin, make_client, make_manager


class BudgetRequestServiceTests(TestCase):
    def setUp(self):
        self.client_user = make_client()
        self.manager = make_manager()
        self.admin = make_admin()

    def test_client_can_submit_and_only_sees_owned_requests(self):
        other_client = make_client("another-client")
        BudgetRequest.objects.create(
            requester=other_client,
            project_name="Other request",
            justification="Other client equipment",
            requested_amount=Decimal("100.00"),
        )
        result = create_budget_request(
            actor=self.client_user,
            data=BudgetRequestInputDTO(
                project_name="Warehouse",
                justification="Equipment for phase one",
                requested_amount=Decimal("4500.00"),
            ),
        )

        self.assertTrue(result.success)
        requests = get_request_list_page(actor=self.client_user)["requests"]
        self.assertEqual([item["id"] for item in requests], [result.request_id])

    def test_client_request_list_includes_reviewer_feedback(self):
        BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
            status=BudgetRequest.Status.REJECTED,
            decision_notes="Please submit an updated estimate.",
            decided_by=self.manager,
        )

        page = get_request_list_page(actor=self.client_user)

        self.assertEqual(page["page_title"], "My requests")
        self.assertEqual(
            page["requests"][0]["decision_notes"],
            "Please submit an updated estimate.",
        )

    def test_client_cannot_view_another_clients_request_or_decide(self):
        request = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
        )
        with self.assertRaises(PermissionDenied):
            get_request_detail_page(actor=make_client("another"), request_id=request.pk)
        with self.assertRaises(PermissionDenied):
            decide_budget_request(
                actor=self.client_user,
                request_id=request.pk,
                data=DecisionInputDTO(decision="approve", decision_notes=""),
            )

    def test_manager_can_approve_once_and_admin_can_view_all(self):
        request = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
        )
        self.assertTrue(
            get_request_detail_page(actor=self.manager, request_id=request.pk)["can"]["decide"]
        )
        self.assertEqual(len(get_request_list_page(actor=self.admin)["requests"]), 1)
        result = decide_budget_request(
            actor=self.manager,
            request_id=request.pk,
            data=DecisionInputDTO(decision="approve", decision_notes="Within budget."),
        )

        request.refresh_from_db()
        self.assertTrue(result.success)
        self.assertEqual(request.status, BudgetRequest.Status.APPROVED)
        self.assertEqual(request.decided_by, self.manager)
        self.assertIsNotNone(request.decided_at)
        self.assertFalse(
            get_request_detail_page(actor=self.manager, request_id=request.pk)["can"]["decide"]
        )

        repeated = decide_budget_request(
            actor=self.manager,
            request_id=request.pk,
            data=DecisionInputDTO(decision="reject", decision_notes="No longer needed."),
        )
        self.assertFalse(repeated.success)
        self.assertIn("non_field_errors", repeated.errors)

    def test_admin_can_view_financial_totals_but_manager_cannot(self):
        BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
        )
        BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Office furniture",
            justification="Desks and chairs",
            requested_amount=Decimal("1200.00"),
            status=BudgetRequest.Status.APPROVED,
        )
        totals = get_request_list_page(actor=self.admin)["totals"]
        self.assertEqual(
            (totals["pending"], totals["approved"]),
            ("4500.00", "1200.00"),
        )
        self.assertNotIn("totals", get_request_list_page(actor=self.manager))

    def test_manager_queue_separates_pending_requests_from_decisions(self):
        pending = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
        )
        approved = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Office furniture",
            justification="Desks and chairs",
            requested_amount=Decimal("1200.00"),
            status=BudgetRequest.Status.APPROVED,
        )

        page = get_request_list_page(actor=self.manager)

        self.assertEqual(page["page_title"], "Approval queue")
        self.assertTrue(page["can"]["review"])
        self.assertEqual(
            [item["id"] for item in page["request_sections"][0]["requests"]],
            [pending.pk],
        )
        self.assertEqual(
            [item["id"] for item in page["request_sections"][1]["requests"]],
            [approved.pk],
        )
        self.assertFalse(get_request_list_page(actor=self.client_user)["can"]["review"])

    def test_client_can_update_and_withdraw_only_their_pending_request(self):
        request = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
        )
        result = update_budget_request(
            actor=self.client_user,
            request_id=request.pk,
            data=BudgetRequestInputDTO(
                project_name="Updated warehouse",
                justification="Updated equipment",
                requested_amount=Decimal("5000.00"),
            ),
        )
        self.assertTrue(result.success)
        request.refresh_from_db()
        self.assertEqual(request.project_name, "Updated warehouse")
        self.assertEqual(request.requested_amount, Decimal("5000.00"))

        result = withdraw_budget_request(actor=self.client_user, request_id=request.pk)
        self.assertTrue(result.success)
        self.assertFalse(BudgetRequest.objects.filter(pk=request.pk).exists())

    def test_client_cannot_change_or_withdraw_a_decided_request(self):
        request = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
            status=BudgetRequest.Status.APPROVED,
        )
        with self.assertRaises(PermissionDenied):
            update_budget_request(
                actor=self.client_user,
                request_id=request.pk,
                data=BudgetRequestInputDTO(
                    project_name="Changed",
                    justification="Changed",
                    requested_amount=Decimal("10.00"),
                ),
            )
        with self.assertRaises(PermissionDenied):
            withdraw_budget_request(actor=self.client_user, request_id=request.pk)

    def test_only_admin_can_permanently_delete_requests(self):
        request = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
        )
        with self.assertRaises(PermissionDenied):
            delete_budget_request(actor=self.manager, request_id=request.pk)
        result = delete_budget_request(actor=self.admin, request_id=request.pk)
        self.assertTrue(result.success)
        self.assertFalse(BudgetRequest.objects.filter(pk=request.pk).exists())

    def test_admin_cannot_decide_requests_without_manager_role(self):
        request = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
        )
        with self.assertRaises(PermissionDenied):
            decide_budget_request(
                actor=self.admin,
                request_id=request.pk,
                data=DecisionInputDTO(decision="approve", decision_notes=""),
            )

    def test_rejection_requires_a_reason_and_invalid_amount_is_reported(self):
        invalid = create_budget_request(
            actor=self.client_user,
            data=BudgetRequestInputDTO(
                project_name="Warehouse",
                justification="Equipment",
                requested_amount=Decimal("0"),
            ),
        )
        self.assertFalse(invalid.success)
        self.assertIn("requested_amount", invalid.errors)

        request = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
        )
        result = decide_budget_request(
            actor=self.manager,
            request_id=request.pk,
            data=DecisionInputDTO(decision="reject", decision_notes=""),
        )
        self.assertFalse(result.success)
        self.assertIn("decision_notes", result.errors)

    def test_user_without_a_budget_role_is_denied(self):
        from django.contrib.auth import get_user_model

        user = get_user_model().objects.create_user("unassigned", password="pass")
        with self.assertRaises(PermissionDenied):
            get_request_list_page(actor=user)
