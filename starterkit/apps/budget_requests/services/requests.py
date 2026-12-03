from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone

from apps.budget_requests.domain import policies
from apps.budget_requests.domain.models import BudgetRequest
from apps.budget_requests.domain.roles import CLIENT_ROLE, MANAGER_ROLE
from apps.budget_requests.dto.requests import (
    BudgetRequestInputDTO,
    BudgetRequestResultDTO,
    DecisionInputDTO,
)
from apps.budget_requests.selectors import requests as request_selectors
from apps.budget_requests.selectors.roles import roles_for_user


def get_request_list_page(*, actor) -> dict:
    roles = roles_for_user(actor)
    _ensure_allowed(policies.can_access_portal(roles=roles))
    owner_id = (
        actor.pk
        if CLIENT_ROLE in roles and not policies.can_view_all_requests(roles=roles)
        else None
    )
    queryset = request_selectors.budget_request_list(requester_id=owner_id)
    requests = [_request_props(item) for item in queryset]
    if CLIENT_ROLE in roles and not policies.can_view_all_requests(roles=roles):
        page_title = "My requests"
        page_description = "Track your submissions, statuses, and reviewer feedback."
    elif policies.can_review_requests(roles=roles):
        page_title = "Approval queue"
        page_description = "Review pending requests and revisit past decisions."
    else:
        page_title = "All budget requests"
        page_description = "Review system-wide requests and funding totals."
    props = {
        "requests": requests,
        "can": {
            "create": policies.can_create_request(roles=roles),
            "review": policies.can_review_requests(roles=roles),
        },
        "role": _primary_role(roles),
        "page_title": page_title,
        "page_description": page_description,
    }
    if MANAGER_ROLE in roles:
        props["request_sections"] = [
            {
                "title": "Awaiting review",
                "empty_message": "No requests are waiting for review.",
                "requests": [
                    item for item in requests if item["status"] == BudgetRequest.Status.PENDING
                ],
            },
            {
                "title": "Historical decisions",
                "empty_message": "No decisions have been recorded yet.",
                "requests": [
                    item for item in requests if item["status"] != BudgetRequest.Status.PENDING
                ],
            },
        ]
    if policies.can_delete_request(roles=roles):
        props["totals"] = {
            key: f"{value:.2f}"
            for key, value in request_selectors.budget_request_totals().items()
        }
    return props


def get_request_create_page(*, actor, data: BudgetRequestInputDTO | None = None, errors=None) -> dict:
    roles = roles_for_user(actor)
    _ensure_allowed(policies.can_create_request(roles=roles))
    return {
        "form": _form_props(data),
        "errors": errors or {},
        "role": _primary_role(roles),
    }


def create_budget_request(*, actor, data: BudgetRequestInputDTO) -> BudgetRequestResultDTO:
    roles = roles_for_user(actor)
    _ensure_allowed(policies.can_create_request(roles=roles))

    request = BudgetRequest(
        requester=actor,
        project_name=data.project_name.strip(),
        justification=data.justification.strip(),
        requested_amount=data.requested_amount,
    )
    errors = _model_errors(request)
    if errors:
        return BudgetRequestResultDTO(
            success=False,
            request_id=None,
            message="",
            errors=errors,
            page_props=get_request_create_page(actor=actor, data=data, errors=errors),
        )

    request.save()
    return BudgetRequestResultDTO(
        success=True,
        request_id=request.pk,
        message="Budget request submitted for approval.",
        errors={},
    )


def get_request_edit_page(
    *, actor, request_id: int, data: BudgetRequestInputDTO | None = None, errors=None
) -> dict:
    roles = roles_for_user(actor)
    _ensure_allowed(policies.can_access_portal(roles=roles))
    budget_request = _get_request_or_404(request_id)
    _ensure_allowed(
        policies.can_edit_request(
            roles=roles,
            actor_id=actor.pk,
            requester_id=budget_request.requester_id,
            status=budget_request.status,
        )
    )
    return {
        "budget_request": _request_props(budget_request),
        "form": _form_props(data) if data else _form_props_from_request(budget_request),
        "errors": errors or {},
        "role": _primary_role(roles),
    }


def update_budget_request(
    *, actor, request_id: int, data: BudgetRequestInputDTO
) -> BudgetRequestResultDTO:
    roles = roles_for_user(actor)
    _ensure_allowed(policies.can_access_portal(roles=roles))
    with transaction.atomic():
        budget_request = request_selectors.budget_request_get(request_id, for_update=True)
        if budget_request is None:
            raise Http404("Budget request not found.")
        _ensure_allowed(
            policies.can_edit_request(
                roles=roles,
                actor_id=actor.pk,
                requester_id=budget_request.requester_id,
                status=budget_request.status,
            )
        )
        budget_request.project_name = data.project_name.strip()
        budget_request.justification = data.justification.strip()
        budget_request.requested_amount = data.requested_amount
        errors = _model_errors(budget_request)
        if errors:
            return BudgetRequestResultDTO(
                success=False,
                request_id=budget_request.pk,
                message="",
                errors=errors,
                page_props=get_request_edit_page(
                    actor=actor, request_id=budget_request.pk, data=data, errors=errors
                ),
            )
        budget_request.save(
            update_fields=("project_name", "justification", "requested_amount", "updated_at")
        )
    return BudgetRequestResultDTO(
        success=True,
        request_id=budget_request.pk,
        message="Budget request updated.",
        errors={},
    )


def withdraw_budget_request(*, actor, request_id: int) -> BudgetRequestResultDTO:
    roles = roles_for_user(actor)
    _ensure_allowed(policies.can_access_portal(roles=roles))
    with transaction.atomic():
        budget_request = request_selectors.budget_request_get(request_id, for_update=True)
        if budget_request is None:
            raise Http404("Budget request not found.")
        _ensure_allowed(
            policies.can_withdraw_request(
                roles=roles,
                actor_id=actor.pk,
                requester_id=budget_request.requester_id,
                status=budget_request.status,
            )
        )
        budget_request.delete()
    return BudgetRequestResultDTO(
        success=True,
        request_id=request_id,
        message="Budget request withdrawn.",
        errors={},
    )


def delete_budget_request(*, actor, request_id: int) -> BudgetRequestResultDTO:
    roles = roles_for_user(actor)
    _ensure_allowed(policies.can_delete_request(roles=roles))
    with transaction.atomic():
        budget_request = request_selectors.budget_request_get(request_id, for_update=True)
        if budget_request is None:
            raise Http404("Budget request not found.")
        budget_request.delete()
    return BudgetRequestResultDTO(
        success=True,
        request_id=request_id,
        message="Budget request permanently deleted.",
        errors={},
    )


def get_request_detail_page(
    *,
    actor,
    request_id: int,
    errors=None,
    decision_data: DecisionInputDTO | None = None,
) -> dict:
    roles = roles_for_user(actor)
    _ensure_allowed(policies.can_access_portal(roles=roles))
    budget_request = _get_request_or_404(request_id)
    _ensure_allowed(
        policies.can_view_request(
            roles=roles,
            actor_id=actor.pk,
            requester_id=budget_request.requester_id,
        )
    )
    return {
        "budget_request": _request_props(budget_request),
        "can": {
            "decide": policies.can_decide_request(roles=roles, status=budget_request.status),
            "edit": policies.can_edit_request(
                roles=roles,
                actor_id=actor.pk,
                requester_id=budget_request.requester_id,
                status=budget_request.status,
            ),
            "withdraw": policies.can_withdraw_request(
                roles=roles,
                actor_id=actor.pk,
                requester_id=budget_request.requester_id,
                status=budget_request.status,
            ),
            "delete": policies.can_delete_request(roles=roles),
        },
        "errors": errors or {},
        "decision_form": {
            "decision": decision_data.decision if decision_data else "approve",
            "decision_notes": decision_data.decision_notes if decision_data else "",
        },
        "role": _primary_role(roles),
    }


def decide_budget_request(
    *, actor, request_id: int, data: DecisionInputDTO
) -> BudgetRequestResultDTO:
    roles = roles_for_user(actor)
    _ensure_allowed(policies.can_access_portal(roles=roles))
    _ensure_allowed(policies.can_review_requests(roles=roles))
    with transaction.atomic():
        budget_request = request_selectors.budget_request_get(request_id, for_update=True)
        if budget_request is None:
            raise Http404("Budget request not found.")
        _ensure_allowed(
            policies.can_view_request(
                roles=roles, actor_id=actor.pk, requester_id=budget_request.requester_id
            )
        )

        errors = _decision_errors(budget_request, data)
        if not policies.can_decide_request(roles=roles, status=budget_request.status):
            errors.setdefault("non_field_errors", []).append(
                "This request is not available for a decision."
            )
        if errors:
            return _decision_failure(actor, budget_request, data, errors)

        budget_request.status = (
            BudgetRequest.Status.APPROVED
            if data.decision == "approve"
            else BudgetRequest.Status.REJECTED
        )
        budget_request.decision_notes = data.decision_notes.strip()
        budget_request.decided_by = actor
        budget_request.decided_at = timezone.now()
        budget_request.save(
            update_fields=("status", "decision_notes", "decided_by", "decided_at", "updated_at")
        )

    return BudgetRequestResultDTO(
        success=True,
        request_id=budget_request.pk,
        message=f"Budget request {budget_request.status}.",
        errors={},
    )


def _decision_failure(actor, budget_request, data, errors) -> BudgetRequestResultDTO:
    return BudgetRequestResultDTO(
        success=False,
        request_id=budget_request.pk,
        message="",
        errors=errors,
        page_props=get_request_detail_page(
            actor=actor,
            request_id=budget_request.pk,
            errors=errors,
            decision_data=data,
        ),
    )


def _decision_errors(budget_request: BudgetRequest, data: DecisionInputDTO) -> dict[str, list[str]]:
    errors: dict[str, list[str]] = {}
    if data.decision not in {"approve", "reject"}:
        errors["decision"] = ["Choose approve or reject."]
    if data.decision == "reject" and not data.decision_notes.strip():
        errors["decision_notes"] = ["A reason is required when rejecting a request."]
    if len(data.decision_notes) > 2000:
        errors["decision_notes"] = ["Decision notes cannot exceed 2000 characters."]
    if budget_request.status != BudgetRequest.Status.PENDING:
        errors.setdefault("non_field_errors", []).append("This request has already been decided.")
    return errors


def _model_errors(budget_request: BudgetRequest) -> dict[str, list[str]]:
    try:
        budget_request.full_clean()
    except ValidationError as exc:
        if hasattr(exc, "message_dict"):
            return {
                ("non_field_errors" if field == "__all__" else field): messages
                for field, messages in exc.message_dict.items()
            }
        return {"non_field_errors": list(exc.messages)}
    return {}


def _get_request_or_404(request_id: int) -> BudgetRequest:
    budget_request = request_selectors.budget_request_get(request_id)
    if budget_request is None:
        raise Http404("Budget request not found.")
    return budget_request


def _request_props(budget_request: BudgetRequest) -> dict:
    return {
        "id": budget_request.pk,
        "project_name": budget_request.project_name,
        "justification": budget_request.justification,
        "requested_amount": str(budget_request.requested_amount),
        "status": budget_request.status,
        "decision_notes": budget_request.decision_notes,
        "requester": budget_request.requester.get_username(),
        "decided_by": (
            budget_request.decided_by.get_username() if budget_request.decided_by else None
        ),
        "decided_at": _iso(budget_request.decided_at),
        "created_at": _iso(budget_request.created_at),
    }


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _form_props(data: BudgetRequestInputDTO | None) -> dict:
    if data is None:
        return {"project_name": "", "justification": "", "requested_amount": ""}
    return {
        "project_name": data.project_name,
        "justification": data.justification,
        "requested_amount": (
            str(data.requested_amount) if data.requested_amount is not None else ""
        ),
    }


def _form_props_from_request(budget_request: BudgetRequest) -> dict:
    return {
        "project_name": budget_request.project_name,
        "justification": budget_request.justification,
        "requested_amount": str(budget_request.requested_amount),
    }


def _primary_role(roles: frozenset[str]) -> str:
    return next(
        (role for role in ("Admin", "Manager", "Client") if role in roles),
        "",
    )


def _ensure_allowed(allowed: bool) -> None:
    if not allowed:
        raise PermissionDenied
