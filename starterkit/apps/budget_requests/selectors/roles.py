from django.contrib.auth.models import Group

from apps.budget_requests.domain.roles import ROLE_NAMES


def roles_for_user(user) -> frozenset[str]:
    return frozenset(
        Group.objects.filter(user=user, name__in=ROLE_NAMES).values_list("name", flat=True)
    )


def has_portal_access(user) -> bool:
    return bool(roles_for_user(user).intersection(ROLE_NAMES))
