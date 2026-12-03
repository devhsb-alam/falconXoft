import json
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from inertia import render

from apps.budget_requests.dto.requests import BudgetRequestInputDTO, DecisionInputDTO
from apps.budget_requests.services import requests as request_services


def _request_data(request: HttpRequest) -> dict:
    if request.content_type and "application/json" in request.content_type and request.body:
        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}
    return {key: values[-1] for key, values in request.POST.lists()}


def _parse_str(value) -> str:
    return value if isinstance(value, str) else ""


def _render_validation_errors(
    request: HttpRequest, page: str, props: dict
) -> HttpResponse:
    response = render(request, page, props)
    response.status_code = 422
    return response


def _parse_budget_request(data: dict) -> BudgetRequestInputDTO:
    raw_amount = data.get("requested_amount")
    try:
        amount = Decimal(str(raw_amount)) if raw_amount not in (None, "") else None
        if amount is not None and not amount.is_finite():
            amount = None
    except (InvalidOperation, ValueError):
        amount = None
    return BudgetRequestInputDTO(
        project_name=_parse_str(data.get("project_name")),
        justification=_parse_str(data.get("justification")),
        requested_amount=amount,
    )


@require_GET
@login_required(login_url="portal_login")
def budget_request_list(request: HttpRequest):
    props = request_services.get_request_list_page(actor=request.user)
    return render(request, "BudgetRequests/Index", props)


@require_http_methods(["GET", "POST"])
@login_required(login_url="portal_login")
def budget_request_create(request: HttpRequest):
    if request.method == "GET":
        return render(
            request,
            "BudgetRequests/Create",
            request_services.get_request_create_page(actor=request.user),
        )

    result = request_services.create_budget_request(
        actor=request.user,
        data=_parse_budget_request(_request_data(request)),
    )
    if not result.success:
        return _render_validation_errors(request, "BudgetRequests/Create", result.page_props)
    messages.success(request, result.message)
    return redirect("budget_request_detail", request_id=result.request_id)


@require_http_methods(["GET", "POST"])
@login_required(login_url="portal_login")
def budget_request_detail(request: HttpRequest, request_id: int):
    if request.method == "GET":
        props = request_services.get_request_detail_page(
            actor=request.user,
            request_id=request_id,
        )
        return render(request, "BudgetRequests/Show", props)

    data = _request_data(request)
    result = request_services.decide_budget_request(
        actor=request.user,
        request_id=request_id,
        data=DecisionInputDTO(
            decision=_parse_str(data.get("decision")),
            decision_notes=_parse_str(data.get("decision_notes")),
        ),
    )
    if not result.success:
        return _render_validation_errors(request, "BudgetRequests/Show", result.page_props)
    messages.success(request, result.message)
    return redirect("budget_request_detail", request_id=request_id)


@require_http_methods(["GET", "POST"])
@login_required(login_url="portal_login")
def budget_request_edit(request: HttpRequest, request_id: int):
    if request.method == "GET":
        return render(
            request,
            "BudgetRequests/Edit",
            request_services.get_request_edit_page(actor=request.user, request_id=request_id),
        )

    result = request_services.update_budget_request(
        actor=request.user,
        request_id=request_id,
        data=_parse_budget_request(_request_data(request)),
    )
    if not result.success:
        return _render_validation_errors(request, "BudgetRequests/Edit", result.page_props)
    messages.success(request, result.message)
    return redirect("budget_request_detail", request_id=request_id)


@require_POST
@login_required(login_url="portal_login")
def budget_request_withdraw(request: HttpRequest, request_id: int):
    result = request_services.withdraw_budget_request(actor=request.user, request_id=request_id)
    messages.success(request, result.message)
    return redirect("budget_requests")


@require_POST
@login_required(login_url="portal_login")
def budget_request_delete(request: HttpRequest, request_id: int):
    result = request_services.delete_budget_request(actor=request.user, request_id=request_id)
    messages.success(request, result.message)
    return redirect("budget_requests")
