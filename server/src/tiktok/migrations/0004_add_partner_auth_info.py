# Generated manually for PartnerAuthInfo, PartnerInfo, and CategoryAsset models

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
        ("tiktok", "0003_add_sample_application_model"),
    ]

    operations = [
        migrations.CreateModel(
            name="PartnerAuthInfo",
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
                ("access_token", models.CharField(max_length=255)),
                (
                    "refresh_token",
                    models.CharField(blank=True, max_length=255, null=True),
                ),
                ("access_expiry_time", models.DateTimeField(blank=True, null=True)),
                ("refresh_expiry_time", models.DateTimeField(blank=True, null=True)),
                ("shop_id", models.CharField(max_length=255, unique=True)),
                ("shop_name", models.CharField(blank=True, max_length=255, null=True)),
                (
                    "shop_cipher",
                    models.CharField(blank=True, max_length=255, null=True),
                ),
            ],
            options={
                "abstract": False,
            },
        ),
        migrations.CreateModel(
            name="PartnerInfo",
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
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="tiktok_partner",
                        to="core.user",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
        ),
        migrations.CreateModel(
            name="CategoryAsset",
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
                    "cipher",
                    models.CharField(
                        help_text="Category asset cipher", max_length=255
                    ),
                ),
                (
                    "target_market",
                    models.CharField(
                        help_text="Target market (e.g., 'US')", max_length=10
                    ),
                ),
                ("category_id", models.IntegerField(help_text="Category ID")),
                (
                    "category_name",
                    models.CharField(help_text="Category name", max_length=255),
                ),
                (
                    "partner_info",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="category_assets",
                        to="tiktok.partnerinfo",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
        ),
        migrations.AlterUniqueTogether(
            name="categoryasset",
            unique_together={("partner_info", "cipher")},
        ),
    ]
