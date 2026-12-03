from apps.budget_requests.domain.roles import ADMIN_ROLE, CLIENT_ROLE, MANAGER_ROLE


def can_access_portal(*, roles: frozenset[str]) -> bool:
    return bool(roles.intersection({CLIENT_ROLE, MANAGER_ROLE, ADMIN_ROLE}))


def can_create_request(*, roles: frozenset[str]) -> bool:
    return CLIENT_ROLE in roles


def can_review_requests(*, roles: frozenset[str]) -> bool:
    return MANAGER_ROLE in roles


def can_edit_request(
    *, roles: frozenset[str], actor_id: int, requester_id: int, status: str
) -> bool:
    return CLIENT_ROLE in roles and actor_id == requester_id and status == "pending"


def can_withdraw_request(
    *, roles: frozenset[str], actor_id: int, requester_id: int, status: str
) -> bool:
    return can_edit_request(
        roles=roles,
        actor_id=actor_id,
        requester_id=requester_id,
        status=status,
    )


def can_delete_request(*, roles: frozenset[str]) -> bool:
    return ADMIN_ROLE in roles


def can_view_all_requests(*, roles: frozenset[str]) -> bool:
    return bool(roles.intersection({MANAGER_ROLE, ADMIN_ROLE}))


def can_view_request(*, roles: frozenset[str], actor_id: int, requester_id: int) -> bool:
    return can_view_all_requests(roles=roles) or (
        CLIENT_ROLE in roles and actor_id == requester_id
    )


def can_decide_request(*, roles: frozenset[str], status: str) -> bool:
    return status == "pending" and can_review_requests(roles=roles)
