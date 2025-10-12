# Generated manually to add showcase tracking fields to AffiliateLink model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tiktok", "0016_add_affiliate_link_model"),
    ]

    operations = [
        migrations.AddField(
            model_name="affiliatelink",
            name="used_in_showcase",
            field=models.BooleanField(
                default=False,
                help_text="Whether this link has been used to replace a showcase product"
            ),
        ),
        migrations.AddField(
            model_name="affiliatelink",
            name="showcase_updated_at",
            field=models.DateTimeField(
                blank=True,
                null=True,
                help_text="When the showcase was updated with this link"
            ),
        ),
    ]
