# Generated migration for adding open_id field to TTCreator

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0028_add_discord_invite_code_to_auth_session'),
    ]

    operations = [
        migrations.AddField(
            model_name='ttcreator',
            name='open_id',
            field=models.CharField(
                blank=True,
                help_text='TikTok Open ID from token exchange response (used for auth status checks)',
                max_length=255,
                null=True
            ),
        ),
    ]

