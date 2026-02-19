# Generated migration for affiliate link error tracking

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0031_add_affiliate_link_to_campaign_products'),
    ]

    operations = [
        migrations.AddField(
            model_name='campaignproduct',
            name='affiliate_link_error',
            field=models.TextField(blank=True, help_text='Error message if affiliate link generation failed', null=True),
        ),
        migrations.AddField(
            model_name='campaignproduct',
            name='affiliate_link_failed_at',
            field=models.DateTimeField(blank=True, help_text='When the affiliate link generation failed', null=True),
        ),
    ]

