# Generated manually to increase token field sizes for PartnerAuthInfo to 2000 characters

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tiktok", "0011_increase_partner_token_field_sizes"),
    ]

    operations = [
        migrations.AlterField(
            model_name="partnerauthinfo",
            name="access_token",
            field=models.CharField(max_length=2000),
        ),
        migrations.AlterField(
            model_name="partnerauthinfo",
            name="refresh_token",
            field=models.CharField(blank=True, max_length=2000, null=True),
        ),
    ]
