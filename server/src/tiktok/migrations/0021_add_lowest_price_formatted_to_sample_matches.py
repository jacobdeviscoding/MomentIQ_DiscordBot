# Generated manually to add lowest_price_formatted field to SampleProductMatch

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0020_add_main_image_to_showcase_updates'),
    ]

    operations = [
        migrations.AddField(
            model_name='sampleproductmatch',
            name='lowest_price_formatted',
            field=models.CharField(blank=True, max_length=100, null=True),
        ),
    ]
