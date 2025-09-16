# Generated manually for NewSampleApplication model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("tiktok", "0004_add_partner_auth_info"),
    ]

    operations = [
        migrations.CreateModel(
            name="NewSampleApplication",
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
                    "discord_id",
                    models.CharField(
                        help_text="Discord ID of the creator (for easy reference)",
                        max_length=100,
                    ),
                ),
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
                    models.CharField(
                        blank=True, help_text="Product SKU ID", max_length=100
                    ),
                ),
                (
                    "product_title",
                    models.CharField(
                        blank=True, help_text="Product title/name", max_length=500
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        blank=True,
                        help_text="Sample application status when detected as NEW",
                        max_length=50,
                    ),
                ),
                (
                    "sku_sale_property_value_names",
                    models.JSONField(
                        default=list,
                        help_text="List of SKU property value names (e.g., ['Color: Red', 'Size: M'])",
                    ),
                ),
                (
                    "detected_at",
                    models.DateTimeField(
                        auto_now_add=True,
                        help_text="When this NEW application was detected",
                    ),
                ),
                (
                    "sync_run_id",
                    models.CharField(
                        blank=True,
                        help_text="ID of the sync run that detected this (for tracking)",
                        max_length=100,
                    ),
                ),
                (
                    "notification_sent",
                    models.BooleanField(
                        default=False,
                        help_text="Whether notification was sent for this NEW application",
                    ),
                ),
                (
                    "notification_sent_at",
                    models.DateTimeField(
                        blank=True,
                        help_text="When notification was sent",
                        null=True,
                    ),
                ),
                (
                    "creator",
                    models.ForeignKey(
                        help_text="The TikTok creator who got the new sample application",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="new_sample_applications",
                        to="tiktok.ttcreator",
                    ),
                ),
                (
                    "sample_application_record",
                    models.ForeignKey(
                        help_text="Reference to the full sample application record",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="new_application_records",
                        to="tiktok.sampleapplication",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
        ),
        migrations.AlterUniqueTogether(
            name="newsampleapplication",
            unique_together={("creator", "sample_application_id")},
        ),
        migrations.AddIndex(
            model_name="newsampleapplication",
            index=models.Index(
                fields=["creator", "detected_at"], name="tiktok_news_creator_b8b8b8_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="newsampleapplication",
            index=models.Index(
                fields=["discord_id", "detected_at"], name="tiktok_news_discord_c9c9c9_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="newsampleapplication",
            index=models.Index(
                fields=["sample_application_id"], name="tiktok_news_sample__d0d0d0_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="newsampleapplication",
            index=models.Index(
                fields=["notification_sent", "detected_at"], name="tiktok_news_notific_e1e1e1_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="newsampleapplication",
            index=models.Index(
                fields=["sync_run_id"], name="tiktok_news_sync_ru_f2f2f2_idx"
            ),
        ),
    ]
