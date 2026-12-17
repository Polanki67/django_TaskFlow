from django.conf import settings
from django.db import migrations


def assign_legacy_tasks(apps, schema_editor):
    Task = apps.get_model('main', 'Task')
    user_model = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    users = user_model.objects.using(schema_editor.connection.alias)

    if users.count() == 1:
        sole_user = users.first()
        Task.objects.using(schema_editor.connection.alias).filter(
            owner__isnull=True,
        ).update(owner_id=sole_user.pk)


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0003_quizattempt_participant_task_owner'),
    ]

    operations = [
        migrations.RunPython(assign_legacy_tasks, migrations.RunPython.noop),
    ]
