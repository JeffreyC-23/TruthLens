from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('analysis', '0004_video_and_usage_endpoint_choices'),
    ]

    operations = [
        migrations.AddField(
            model_name='message',
            name='preview_paths',
            field=models.JSONField(blank=True, default=list),
        ),
    ]
