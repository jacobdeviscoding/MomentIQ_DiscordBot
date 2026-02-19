# Generated migration for GMV tracking fields

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0032_add_affiliate_link_error_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='campaignproduct',
            name='current_month_gmv',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text='GMV for the current month',
                max_digits=15,
                null=True
            ),
        ),
        migrations.AddField(
            model_name='campaignproduct',
            name='current_month_gmv_currency',
            field=models.CharField(
                blank=True,
                help_text='Currency of current month GMV',
                max_length=10,
                null=True
            ),
        ),
        migrations.AddField(
            model_name='campaignproduct',
            name='previous_month_gmv',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text='GMV for the previous month',
                max_digits=15,
                null=True
            ),
        ),
        migrations.AddField(
            model_name='campaignproduct',
            name='previous_month_gmv_currency',
            field=models.CharField(
                blank=True,
                help_text='Currency of previous month GMV',
                max_length=10,
                null=True
            ),
        ),
        migrations.AddField(
            model_name='campaignproduct',
            name='monthly_gmv_growth_percentage',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text='Monthly GMV growth percentage ((current - previous) / previous * 100)',
                max_digits=10,
                null=True
            ),
        ),
        migrations.AddField(
            model_name='campaignproduct',
            name='gmv_last_updated_at',
            field=models.DateTimeField(
                blank=True,
                help_text='When GMV data was last updated',
                null=True
            ),
        ),
        migrations.AddIndex(
            model_name='campaignproduct',
            index=models.Index(fields=['gmv_last_updated_at'], name='tiktok_camp_gmv_las_idx'),
        ),
        migrations.AddIndex(
            model_name='campaignproduct',
            index=models.Index(fields=['monthly_gmv_growth_percentage'], name='tiktok_camp_monthly_idx'),
        ),
    ]

