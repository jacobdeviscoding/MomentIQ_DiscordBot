# Generated migration for adding discord_invite_code to AuthSession

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0027_add_auth_session_model'),
    ]

    operations = [
        migrations.AddField(
            model_name='authsession',
            name='discord_invite_code',
            field=models.CharField(
                blank=True,
                help_text='Unique Discord invite code for auto-linking',
                max_length=20,
                null=True,
            ),
        ),
    ]

