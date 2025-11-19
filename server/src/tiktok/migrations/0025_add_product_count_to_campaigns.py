# Generated migration for adding product_count field to Campaign model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0024_add_timeout_campaigns_model'),
    ]

    operations = [
        migrations.AddField(
            model_name='campaign',
            name='product_count',
            field=models.IntegerField(default=0, help_text='Number of products associated with this campaign'),
        ),
        migrations.AddIndex(
            model_name='campaign',
            index=models.Index(fields=['product_count'], name='tiktok_campa_product_count_idx'),
        ),
        migrations.RunSQL(
            # Update existing campaigns with their current product counts
            sql="""
                UPDATE tiktok_campaigns 
                SET product_count = (
                    SELECT COUNT(*) 
                    FROM tiktok_campaign_products 
                    WHERE tiktok_campaign_products.campaign_id = tiktok_campaigns.campaign_id
                );
            """,
            reverse_sql="""
                UPDATE tiktok_campaigns SET product_count = 0;
            """
        ),
    ]
