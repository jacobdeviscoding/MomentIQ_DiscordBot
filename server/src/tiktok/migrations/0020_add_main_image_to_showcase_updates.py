# Generated manually for adding main_image field to ShowcaseUpdate model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0019_add_main_image_to_showcase_products'),
    ]

    operations = [
        migrations.AddField(
            model_name='showcaseupdate',
            name='main_image',
            field=models.URLField(blank=True, help_text='Main product image URL (fetched from ShowcaseProduct)', max_length=500),
        ),
    ]
