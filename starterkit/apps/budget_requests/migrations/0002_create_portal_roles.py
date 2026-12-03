from django.db import migrations


def create_portal_roles(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    for role_name in ("Client", "Manager", "Admin"):
        Group.objects.get_or_create(name=role_name)


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("budget_requests", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_portal_roles, migrations.RunPython.noop),
    ]
