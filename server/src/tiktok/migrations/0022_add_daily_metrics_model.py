# Generated manually to add DailyMetric model for historical metrics tracking

from django.db import migrations, models
import django.utils.timezone
from decimal import Decimal


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0021_add_lowest_price_formatted_to_sample_matches'),
    ]

    operations = [
        migrations.CreateModel(
            name='DailyMetric',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('metric_date', models.DateField(default=django.utils.timezone.now, help_text='Date for this daily metric snapshot', unique=True)),
                ('total_creators', models.IntegerField(default=0, help_text='Total number of creators in TTCreator table')),
                ('total_products_substituted', models.IntegerField(default=0, help_text='Cumulative total of products substituted (ShowcaseUpdate count)')),
                ('total_products_in_system', models.IntegerField(default=0, help_text='Total number of products in CampaignProduct table')),
                ('avg_products_per_creator', models.DecimalField(decimal_places=2, default=Decimal('0.00'), help_text='Average products per creator (Total Products Substituted / Total Creators)', max_digits=10)),
                ('gmv_generated', models.DecimalField(decimal_places=2, default=Decimal('0.00'), help_text='Gross Merchandise Value - sum of all product prices from matched products', max_digits=15)),
                ('gmv_currency', models.CharField(default='USD', help_text='Currency for GMV calculation', max_length=10)),
                ('creators_growth', models.IntegerField(blank=True, help_text='Change in creators from previous day', null=True)),
                ('products_substituted_growth', models.IntegerField(blank=True, help_text='New products substituted since previous day', null=True)),
                ('products_in_system_growth', models.IntegerField(blank=True, help_text='Change in total products from previous day', null=True)),
                ('gmv_growth', models.DecimalField(blank=True, decimal_places=2, help_text='Change in GMV from previous day', max_digits=15, null=True)),
                ('collection_status', models.CharField(choices=[('SUCCESS', 'Success'), ('PARTIAL', 'Partial Success'), ('FAILED', 'Failed')], default='SUCCESS', help_text='Status of the daily metric collection', max_length=20)),
                ('collection_notes', models.TextField(blank=True, help_text='Notes about the metric collection process', null=True)),
            ],
            options={
                'verbose_name': 'Daily Metric',
                'verbose_name_plural': 'Daily Metrics',
                'db_table': 'tiktok_daily_metrics',
                'ordering': ['-metric_date'],
            },
        ),
        migrations.AddIndex(
            model_name='dailymetric',
            index=models.Index(fields=['metric_date'], name='tiktok_dail_metric__b8e8b8_idx'),
        ),
        migrations.AddIndex(
            model_name='dailymetric',
            index=models.Index(fields=['collection_status'], name='tiktok_dail_collect_c8b8a8_idx'),
        ),
    ]
