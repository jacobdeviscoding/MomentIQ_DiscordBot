# Generated manually to add CampaignProduct model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tiktok", "0013_add_campaign_model"),
    ]

    operations = [
        migrations.CreateModel(
            name="CampaignProduct",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("product_id", models.CharField(db_index=True, max_length=100)),
                ("campaign_id", models.CharField(db_index=True, max_length=100)),
                ("name", models.CharField(max_length=1000)),
                ("shop_name", models.CharField(db_index=True, max_length=200)),
                ("main_image_url", models.URLField(blank=True, max_length=2000, null=True)),
                ("product_description", models.TextField(blank=True, null=True)),
                ("category_id", models.CharField(blank=True, db_index=True, max_length=100, null=True)),
                ("category_name", models.CharField(blank=True, max_length=200, null=True)),
                ("review_status", models.CharField(db_index=True, max_length=50)),
                ("is_available", models.BooleanField(db_index=True, default=True)),
                ("lowest_price_amount", models.CharField(blank=True, max_length=50, null=True)),
                ("lowest_price_currency", models.CharField(blank=True, max_length=10, null=True)),
                ("highest_price_amount", models.CharField(blank=True, max_length=50, null=True)),
                ("highest_price_currency", models.CharField(blank=True, max_length=10, null=True)),
                ("inventory", models.BigIntegerField(blank=True, null=True)),
                ("product_sales", models.BigIntegerField(blank=True, null=True)),
                ("sample_quota", models.IntegerField(blank=True, null=True)),
                ("total_commission_rate", models.IntegerField(blank=True, null=True)),
                ("creator_commission_rate", models.IntegerField(blank=True, null=True)),
                ("partner_commission_rate", models.IntegerField(blank=True, null=True)),
                ("open_collaboration_commission_rate", models.IntegerField(blank=True, null=True)),
                ("sku_information_list", models.JSONField(blank=True, null=True)),
                ("raw_data", models.JSONField(blank=True, null=True)),
                ("last_synced_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "db_table": "tiktok_campaign_products",
            },
        ),
        migrations.AddConstraint(
            model_name="campaignproduct",
            constraint=models.UniqueConstraint(
                fields=("product_id", "campaign_id"), name="tiktok_campaignproduct_product_id_campaign_id_uniq"
            ),
        ),
        migrations.AddIndex(
            model_name="campaignproduct",
            index=models.Index(fields=["product_id", "campaign_id"], name="tiktok_campaign_products_product_campaign_idx"),
        ),
        migrations.AddIndex(
            model_name="campaignproduct",
            index=models.Index(fields=["campaign_id", "review_status"], name="tiktok_campaign_products_campaign_status_idx"),
        ),
        migrations.AddIndex(
            model_name="campaignproduct",
            index=models.Index(fields=["shop_name", "is_available"], name="tiktok_campaign_products_shop_available_idx"),
        ),
        migrations.AddIndex(
            model_name="campaignproduct",
            index=models.Index(fields=["category_id", "review_status"], name="tiktok_campaign_products_category_status_idx"),
        ),
        migrations.AddIndex(
            model_name="campaignproduct",
            index=models.Index(fields=["last_synced_at"], name="tiktok_campaign_products_synced_at_idx"),
        ),
    ]
