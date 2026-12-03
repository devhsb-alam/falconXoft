from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.budget_requests.domain.models import BudgetRequest
from apps.budget_requests.tests.factories import make_admin, make_client, make_manager


class BudgetRequestViewTests(TestCase):
    def setUp(self):
        self.client_user = make_client()
        self.manager = make_manager()
        self.admin = make_admin()
        self.budget_request = BudgetRequest.objects.create(
            requester=self.client_user,
            project_name="Warehouse",
            justification="Equipment",
            requested_amount=Decimal("4500.00"),
        )

    def test_client_can_update_pending_request_from_endpoint(self):
        self.client.force_login(self.client_user)
        response = self.client.post(
            reverse("budget_request_edit", args=[self.budget_request.pk]),
            {
                "project_name": "Updated warehouse",
                "justification": "Updated equipment",
                "requested_amount": "5000.00",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.budget_request.refresh_from_db()
        self.assertEqual(self.budget_request.project_name, "Updated warehouse")
        self.assertEqual(self.budget_request.requested_amount, Decimal("5000.00"))

    def test_client_cannot_use_decision_endpoint(self):
        self.client.force_login(self.client_user)
        response = self.client.post(
            reverse("budget_request_detail", args=[self.budget_request.pk]),
            {"decision": "approve", "decision_notes": ""},
        )
        self.assertEqual(response.status_code, 403)
        self.budget_request.refresh_from_db()
        self.assertEqual(self.budget_request.status, BudgetRequest.Status.PENDING)

    def test_manager_rejection_requires_feedback(self):
        self.client.force_login(self.manager)
        response = self.client.post(
            reverse("budget_request_detail", args=[self.budget_request.pk]),
            {"decision": "reject", "decision_notes": ""},
        )
        self.assertEqual(response.status_code, 422)
        self.budget_request.refresh_from_db()
        self.assertEqual(self.budget_request.status, BudgetRequest.Status.PENDING)

    def test_manager_approval_updates_request_and_redirects_to_detail(self):
        self.client.force_login(self.manager)
        response = self.client.post(
            reverse("budget_request_detail", args=[self.budget_request.pk]),
            {"decision": "approve", "decision_notes": "Approved for this quarter."},
        )

        self.assertRedirects(
            response,
            reverse("budget_request_detail", args=[self.budget_request.pk]),
            fetch_redirect_response=False,
        )
        self.budget_request.refresh_from_db()
        self.assertEqual(self.budget_request.status, BudgetRequest.Status.APPROVED)
        self.assertEqual(self.budget_request.decision_notes, "Approved for this quarter.")

    def test_only_admin_can_delete_from_endpoint(self):
        self.client.force_login(self.manager)
        denied = self.client.post(
            reverse("budget_request_delete", args=[self.budget_request.pk])
        )
        self.assertEqual(denied.status_code, 403)
        self.assertTrue(BudgetRequest.objects.filter(pk=self.budget_request.pk).exists())

        self.client.force_login(self.admin)
        deleted = self.client.post(
            reverse("budget_request_delete", args=[self.budget_request.pk])
        )
        self.assertEqual(deleted.status_code, 302)
        self.assertFalse(BudgetRequest.objects.filter(pk=self.budget_request.pk).exists())

    def test_unauthorized_inertia_request_renders_a_friendly_403_page(self):
        other_client = make_client("other-client")
        self.client.force_login(other_client)

        response = self.client.get(
            reverse("budget_request_detail", args=[self.budget_request.pk]),
            HTTP_X_INERTIA="true",
            HTTP_X_INERTIA_VERSION="1.0",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["component"], "Errors/Forbidden")

    def test_portal_login_page_uses_portal_login_route(self):
        response = self.client.get(
            reverse("portal_login"),
            HTTP_X_INERTIA="true",
            HTTP_X_INERTIA_VERSION="1.0",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["props"]["login_route"], "portal_login")

    def test_client_can_sign_in_through_the_portal_login_route(self):
        response = self.client.post(
            reverse("portal_login"),
            {
                "username": self.client_user.get_username(),
                "password": "c0rrect-Horse-battery",
            },
        )

        self.assertRedirects(
            response,
            reverse("budget_requests"),
            fetch_redirect_response=False,
        )
