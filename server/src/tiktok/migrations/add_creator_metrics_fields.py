"""
Django migration to add per-creator metrics fields to TTCreator table
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0001_initial'),  # Replace with your latest migration
    ]

    operations = [
        migrations.AddField(
            model_name='ttcreator',
            name='products_substituted',
            field=models.IntegerField(
                default=0,
                help_text='Total number of products substituted with higher commission rates'
            ),
        ),
        migrations.AddField(
            model_name='ttcreator',
            name='gmv_generated',
            field=models.DecimalField(
                decimal_places=2,
                default=0.00,
                help_text='Total GMV (Gross Merchandise Value) generated from showcase updates',
                max_digits=12
            ),
        ),
        migrations.AddField(
            model_name='ttcreator',
            name='metrics_last_updated',
            field=models.DateTimeField(
                blank=True,
                help_text='When the metrics were last updated',
                null=True
            ),
        ),
    ]
