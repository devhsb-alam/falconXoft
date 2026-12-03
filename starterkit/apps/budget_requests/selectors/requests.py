from decimal import Decimal

from django.db.models import Q, QuerySet, Sum

from apps.budget_requests.domain.models import BudgetRequest


def budget_request_list(*, requester_id: int | None = None, status: str = "") -> QuerySet:
    queryset = BudgetRequest.objects.select_related("requester", "decided_by")
    if requester_id is not None:
        queryset = queryset.filter(requester_id=requester_id)
    if status in {choice.value for choice in BudgetRequest.Status}:
        queryset = queryset.filter(status=status)
    return queryset.order_by("-created_at", "-pk")


def budget_request_get(request_id: int, *, for_update: bool = False) -> BudgetRequest | None:
    queryset = BudgetRequest.objects.select_related("requester", "decided_by")
    if for_update:
        queryset = queryset.select_for_update()
    return queryset.filter(pk=request_id).first()


def budget_request_totals() -> dict[str, Decimal]:
    aggregates = {"total": Sum("requested_amount")}
    aggregates.update(
        {
            status.value: Sum("requested_amount", filter=Q(status=status))
            for status in BudgetRequest.Status
        }
    )
    totals = BudgetRequest.objects.aggregate(**aggregates)
    return {key: value or Decimal("0") for key, value in totals.items()}
