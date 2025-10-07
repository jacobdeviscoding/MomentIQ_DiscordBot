# Generated manually to allow null discord_id in PartnerInfo

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("tiktok", "0009_remove_unnecessary_showcase_product_fields"),
    ]

    operations = [
        migrations.AlterField(
            model_name="partnerinfo",
            name="discord_id",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="tiktok_partner",
                to="core.user",
            ),
        ),
    ]
