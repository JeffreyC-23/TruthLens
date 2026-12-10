# Generated for guest free-check tiers and account pauses.

from django.db import migrations, models
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('analysis', '0002_usage_events'),
    ]

    operations = [
        migrations.AddField(
            model_name='usageevent',
            name='tier',
            field=models.CharField(
                choices=[('full', 'full'), ('free', 'free')],
                default='full',
                max_length=16,
            ),
        ),
        migrations.CreateModel(
            name='AccountHold',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('user_id', models.UUIDField(blank=True, null=True)),
                ('guest_id', models.UUIDField(blank=True, null=True)),
                ('status', models.CharField(
                    choices=[('paused', 'paused'), ('active', 'active')],
                    default='paused',
                    max_length=16,
                )),
                ('automatic', models.BooleanField(default=False)),
                ('released_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'account_holds',
            },
        ),
        migrations.AddConstraint(
            model_name='accounthold',
            constraint=models.UniqueConstraint(
                condition=models.Q(user_id__isnull=False),
                fields=('user_id',),
                name='account_hold_user_unique',
            ),
        ),
        migrations.AddConstraint(
            model_name='accounthold',
            constraint=models.UniqueConstraint(
                condition=models.Q(guest_id__isnull=False),
                fields=('guest_id',),
                name='account_hold_guest_unique',
            ),
        ),
        migrations.AddConstraint(
            model_name='accounthold',
            constraint=models.CheckConstraint(
                check=models.Q(user_id__isnull=False) | models.Q(guest_id__isnull=False),
                name='account_hold_has_subject',
            ),
        ),
    ]
