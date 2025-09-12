# Generated manually for SampleApplication model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("tiktok", "0002_sellerauthinfo"),
    ]

    operations = [
        migrations.CreateModel(
            name="SampleApplication",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "sample_application_id",
                    models.CharField(
                        help_text="TikTok sample application ID", max_length=100
                    ),
                ),
                (
                    "sample_product_id",
                    models.CharField(
                        help_text="TikTok sample product ID", max_length=100
                    ),
                ),
                (
                    "sku_id",
                    models.CharField(help_text="SKU ID of the sample product", max_length=100),
                ),
                (
                    "sku_sale_property_value_names",
                    models.JSONField(
                        default=list,
                        help_text="SKU sale property value names (e.g., ['Default', 'Red', 'Large'])",
                    ),
                ),
                (
                    "main_order_id",
                    models.CharField(
                        default="0", help_text="Main order ID", max_length=100
                    ),
                ),
                (
                    "activity_id",
                    models.CharField(
                        blank=True, help_text="Activity ID", max_length=100, null=True
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        help_text="Application status (e.g., 'PENDING', 'APPROVED', 'AWAITING_SHIPMENT')",
                        max_length=50,
                    ),
                ),
                (
                    "creator_fulfillment_id",
                    models.CharField(
                        blank=True,
                        help_text="Creator fulfillment ID",
                        max_length=100,
                        null=True,
                    ),
                ),
                (
                    "expiration_time",
                    models.IntegerField(
                        blank=True, help_text="Expiration time timestamp", null=True
                    ),
                ),
                (
                    "total_suspend_duration",
                    models.IntegerField(
                        blank=True, help_text="Total suspend duration", null=True
                    ),
                ),
                (
                    "fulfillment_status",
                    models.CharField(
                        blank=True,
                        help_text="Fulfillment status (e.g., 'PENDING', 'UNKNOWN')",
                        max_length=50,
                        null=True,
                    ),
                ),
                (
                    "bound_product_status",
                    models.CharField(
                        blank=True,
                        help_text="Bound product status (e.g., 'LIVE', 'UNKNOWN')",
                        max_length=50,
                        null=True,
                    ),
                ),
                (
                    "last_synced_at",
                    models.DateTimeField(
                        auto_now=True,
                        help_text="Last time this record was synced from TikTok API",
                    ),
                ),
                (
                    "creator",
                    models.ForeignKey(
                        help_text="The TikTok creator who requested the sample",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="sample_applications",
                        to="tiktok.ttcreator",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
        ),
        migrations.AddIndex(
            model_name="sampleapplication",
            index=models.Index(
                fields=["creator", "status"], name="tiktok_samp_creator_b8e7c8_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="sampleapplication",
            index=models.Index(
                fields=["sample_application_id"], name="tiktok_samp_sample__c8b9a5_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="sampleapplication",
            index=models.Index(
                fields=["sample_product_id"], name="tiktok_samp_sample__a1b2c3_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="sampleapplication",
            index=models.Index(fields=["status"], name="tiktok_samp_status_d4e5f6_idx"),
        ),
        migrations.AlterUniqueTogether(
            name="sampleapplication",
            unique_together={("creator", "sample_application_id")},
        ),
    ]
