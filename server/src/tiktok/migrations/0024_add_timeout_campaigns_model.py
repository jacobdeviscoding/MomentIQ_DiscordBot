# Generated migration for TimeoutCampaign model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0023_add_calculated_commission_rate'),
    ]

    operations = [
        migrations.CreateModel(
            name='TimeoutCampaign',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='When this record was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='When this record was last updated')),
                ('campaign_id', models.CharField(db_index=True, help_text='Campaign ID that experienced timeout', max_length=100)),
                ('campaign_name', models.CharField(blank=True, help_text='Campaign name (cached from campaign data)', max_length=500, null=True)),
                ('timeout_type', models.CharField(choices=[('FIRST_PAGE', 'First page timeout (504)'), ('PAGINATION', 'Pagination timeout (504)'), ('CONNECTION', 'Connection timeout'), ('READ_TIMEOUT', 'Read timeout')], help_text='Type of timeout error', max_length=50)),
                ('page_number', models.IntegerField(blank=True, help_text='Page number where timeout occurred (if applicable)', null=True)),
                ('page_size', models.IntegerField(blank=True, help_text='Page size when timeout occurred', null=True)),
                ('products_retrieved', models.IntegerField(default=0, help_text='Number of products successfully retrieved before timeout')),
                ('error_message', models.TextField(help_text='Full error message from the timeout')),
                ('http_status_code', models.IntegerField(blank=True, help_text='HTTP status code (e.g., 504)', null=True)),
                ('failure_count', models.IntegerField(default=1, help_text='Number of times this campaign has timed out')),
                ('last_timeout_at', models.DateTimeField(auto_now=True, help_text='When the most recent timeout occurred')),
                ('first_timeout_at', models.DateTimeField(auto_now_add=True, help_text='When the first timeout occurred')),
                ('last_successful_sync_at', models.DateTimeField(blank=True, help_text='When this campaign was last successfully synced', null=True)),
                ('last_successful_product_count', models.IntegerField(blank=True, help_text='Number of products in last successful sync', null=True)),
                ('status', models.CharField(choices=[('ACTIVE', 'Active (still experiencing timeouts)'), ('RESOLVED', 'Resolved (recent successful sync)'), ('BLACKLISTED', 'Blacklisted (too many failures)'), ('INVESTIGATING', 'Under investigation')], default='ACTIVE', help_text='Current status of this timeout campaign', max_length=50)),
                ('campaign_type', models.CharField(blank=True, help_text='Type of campaign (e.g., EXCLUSIVE_TIKTOK_SHOP)', max_length=100, null=True)),
                ('estimated_product_count', models.IntegerField(blank=True, help_text='Estimated total products in campaign (if known)', null=True)),
                ('notes', models.TextField(blank=True, help_text='Manual notes about this timeout campaign', null=True)),
            ],
            options={
                'db_table': 'tiktok_timeout_campaigns',
                'ordering': ['-last_timeout_at', '-failure_count'],
            },
        ),
        migrations.AddIndex(
            model_name='timeoutcampaign',
            index=models.Index(fields=['campaign_id'], name='tiktok_time_campaig_a1b2c3_idx'),
        ),
        migrations.AddIndex(
            model_name='timeoutcampaign',
            index=models.Index(fields=['status', 'failure_count'], name='tiktok_time_status_d4e5f6_idx'),
        ),
        migrations.AddIndex(
            model_name='timeoutcampaign',
            index=models.Index(fields=['timeout_type', 'last_timeout_at'], name='tiktok_time_timeout_g7h8i9_idx'),
        ),
        migrations.AddIndex(
            model_name='timeoutcampaign',
            index=models.Index(fields=['campaign_type', 'status'], name='tiktok_time_campaig_j1k2l3_idx'),
        ),
        migrations.AddConstraint(
            model_name='timeoutcampaign',
            constraint=models.UniqueConstraint(fields=('campaign_id',), name='unique_timeout_campaign_id'),
        ),
    ]
