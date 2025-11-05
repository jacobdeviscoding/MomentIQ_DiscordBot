# Generated manually for calculated commission rate field

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0022_add_daily_metrics_model'),
    ]

    operations = [
        migrations.RunSQL(
            # Forward SQL - Add the column
            """
            ALTER TABLE tiktok_campaign_products
            ADD COLUMN IF NOT EXISTS calculated_commission_rate INTEGER NULL;
            """,
            # Reverse SQL - Remove the column
            """
            ALTER TABLE tiktok_campaign_products
            DROP COLUMN IF EXISTS calculated_commission_rate;
            """
        ),
    ]
