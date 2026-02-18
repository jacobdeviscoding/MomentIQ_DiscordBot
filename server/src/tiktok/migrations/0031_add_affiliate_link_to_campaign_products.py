# Generated migration for adding affiliate_link fields to CampaignProduct

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0030_add_display_name_to_ttcreator'),
    ]

    operations = [
        migrations.AddField(
            model_name='campaignproduct',
            name='affiliate_link',
            field=models.TextField(
                blank=True,
                help_text='Generated affiliate link URL for this product',
                null=True
            ),
        ),
        migrations.AddField(
            model_name='campaignproduct',
            name='affiliate_link_generated_at',
            field=models.DateTimeField(
                blank=True,
                help_text='When the affiliate link was generated',
                null=True
            ),
        ),
        migrations.AddIndex(
            model_name='campaignproduct',
            index=models.Index(
                fields=['affiliate_link_generated_at'],
                name='tiktok_camp_affilia_idx'
            ),
        ),
    ]

