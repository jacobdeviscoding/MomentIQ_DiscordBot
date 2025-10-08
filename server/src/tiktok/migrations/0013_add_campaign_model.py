# Generated manually to add Campaign model for storing TikTok campaign data

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tiktok", "0012_increase_partner_token_field_sizes_to_1000"),
    ]

    operations = [
        migrations.CreateModel(
            name="Campaign",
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
                (
                    "created_at",
                    models.DateTimeField(auto_now_add=True),
                ),
                (
                    "updated_at",
                    models.DateTimeField(auto_now=True),
                ),
                (
                    "campaign_id",
                    models.CharField(
                        help_text="Unique campaign ID from TikTok API",
                        max_length=100,
                        unique=True,
                    ),
                ),
                (
                    "name",
                    models.CharField(
                        help_text="Campaign name",
                        max_length=500,
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        help_text="Campaign status (READY, UPCOMING, ONGOING, CLOSED)",
                        max_length=50,
                    ),
                ),
                (
                    "registration_start_time",
                    models.BigIntegerField(
                        blank=True,
                        help_text="Registration start time as Unix timestamp",
                        null=True,
                    ),
                ),
                (
                    "registration_end_time",
                    models.BigIntegerField(
                        blank=True,
                        help_text="Registration end time as Unix timestamp",
                        null=True,
                    ),
                ),
                (
                    "campaign_start_time",
                    models.BigIntegerField(
                        blank=True,
                        help_text="Campaign start time as Unix timestamp",
                        null=True,
                    ),
                ),
                (
                    "campaign_end_time",
                    models.BigIntegerField(
                        blank=True,
                        help_text="Campaign end time as Unix timestamp",
                        null=True,
                    ),
                ),
                (
                    "campaign_type",
                    models.CharField(
                        blank=True,
                        help_text="Type of campaign (e.g., MY_CAMPAIGNS)",
                        max_length=100,
                        null=True,
                    ),
                ),
                (
                    "raw_data",
                    models.JSONField(
                        blank=True,
                        help_text="Complete raw campaign data from TikTok API",
                        null=True,
                    ),
                ),
                (
                    "last_synced_at",
                    models.DateTimeField(
                        auto_now=True,
                        help_text="When this campaign data was last synced from TikTok API",
                    ),
                ),
            ],
            options={
                "db_table": "tiktok_campaigns",
                "ordering": ["-campaign_start_time", "-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="campaign",
            index=models.Index(fields=["campaign_id"], name="tiktok_campa_campaig_b8e5a5_idx"),
        ),
        migrations.AddIndex(
            model_name="campaign",
            index=models.Index(fields=["status"], name="tiktok_campa_status_8b4c2a_idx"),
        ),
        migrations.AddIndex(
            model_name="campaign",
            index=models.Index(fields=["campaign_start_time"], name="tiktok_campa_campaig_a1b2c3_idx"),
        ),
        migrations.AddIndex(
            model_name="campaign",
            index=models.Index(fields=["campaign_end_time"], name="tiktok_campa_campaig_d4e5f6_idx"),
        ),
        migrations.AddIndex(
            model_name="campaign",
            index=models.Index(fields=["last_synced_at"], name="tiktok_campa_last_sy_g7h8i9_idx"),
        ),
    ]
