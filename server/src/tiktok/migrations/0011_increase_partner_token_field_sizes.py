# Generated manually to increase token field sizes for PartnerAuthInfo

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tiktok", "0010_allow_null_discord_id_in_partnerinfo"),
    ]

    operations = [
        migrations.AlterField(
            model_name="partnerauthinfo",
            name="access_token",
            field=models.CharField(max_length=500),
        ),
        migrations.AlterField(
            model_name="partnerauthinfo",
            name="refresh_token",
            field=models.CharField(blank=True, max_length=500, null=True),
        ),
    ]
