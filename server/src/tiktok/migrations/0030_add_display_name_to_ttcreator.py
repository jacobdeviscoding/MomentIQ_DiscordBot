# Generated migration for adding display_name field to TTCreator

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0029_add_open_id_to_ttcreator'),
    ]

    operations = [
        migrations.AddField(
            model_name='ttcreator',
            name='display_name',
            field=models.CharField(
                blank=True,
                help_text='TikTok display name from user.info.basic API',
                max_length=255,
                null=True
            ),
        ),
    ]

