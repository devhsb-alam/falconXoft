from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Mapping, Sequence


@dataclass(frozen=True)
class BudgetRequestInputDTO:
    project_name: str
    justification: str
    requested_amount: Decimal | None


@dataclass(frozen=True)
class DecisionInputDTO:
    decision: str
    decision_notes: str


@dataclass(frozen=True)
class BudgetRequestResultDTO:
    success: bool
    request_id: int | None
    message: str
    errors: Mapping[str, Sequence[str]]
    page_props: Mapping[str, Any] | None = None
