# Generated manually for adding main_image field to ShowcaseProduct model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0018_add_showcase_update_model'),
    ]

    operations = [
        migrations.AddField(
            model_name='showcaseproduct',
            name='main_image',
            field=models.URLField(blank=True, help_text='URL of the main product image (first image from main_images array)', max_length=500),
        ),
    ]
