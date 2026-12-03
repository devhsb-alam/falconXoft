from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from apps.budget_requests.domain.roles import ADMIN_ROLE, CLIENT_ROLE, MANAGER_ROLE

User = get_user_model()


def make_role_user(username: str, role: str):
    user = User.objects.create_user(username=username, password="c0rrect-Horse-battery")
    group, _ = Group.objects.get_or_create(name=role)
    user.groups.add(group)
    return user


def make_client(username: str = "client"):
    return make_role_user(username, CLIENT_ROLE)


def make_manager(username: str = "manager"):
    return make_role_user(username, MANAGER_ROLE)


def make_admin(username: str = "budget-admin"):
    return make_role_user(username, ADMIN_ROLE)
