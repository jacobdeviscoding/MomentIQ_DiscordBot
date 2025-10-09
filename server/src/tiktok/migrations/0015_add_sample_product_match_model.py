# Generated migration for SampleProductMatch model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0014_add_campaign_product_model'),
    ]

    operations = [
        migrations.CreateModel(
            name='SampleProductMatch',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('creator', models.CharField(db_index=True, max_length=200)),
                ('discord_id', models.CharField(db_index=True, max_length=100)),
                ('sample_application_id', models.CharField(db_index=True, max_length=100)),
                ('sample_product_id', models.CharField(db_index=True, max_length=100)),
                ('campaign_id', models.CharField(db_index=True, max_length=100)),
                ('product_id', models.CharField(db_index=True, max_length=100)),
                ('product_name', models.CharField(max_length=1000)),
                ('shop_name', models.CharField(db_index=True, max_length=200)),
                ('sample_commission_rate', models.IntegerField(blank=True, null=True)),
                ('sample_commission_rate_percentage', models.CharField(blank=True, max_length=20, null=True)),
                ('campaign_total_commission_rate', models.IntegerField(blank=True, null=True)),
                ('campaign_creator_commission_rate', models.IntegerField(blank=True, null=True)),
                ('campaign_partner_commission_rate', models.IntegerField(blank=True, null=True)),
                ('campaign_open_collaboration_commission_rate', models.IntegerField(blank=True, null=True)),
                ('category_id', models.CharField(blank=True, db_index=True, max_length=100, null=True)),
                ('category_name', models.CharField(blank=True, max_length=200, null=True)),
                ('review_status', models.CharField(db_index=True, max_length=50)),
                ('is_available', models.BooleanField(db_index=True, default=True)),
                ('lowest_price_amount', models.CharField(blank=True, max_length=50, null=True)),
                ('lowest_price_currency', models.CharField(blank=True, max_length=10, null=True)),
                ('highest_price_amount', models.CharField(blank=True, max_length=50, null=True)),
                ('highest_price_currency', models.CharField(blank=True, max_length=10, null=True)),
                ('inventory', models.BigIntegerField(blank=True, null=True)),
                ('product_sales', models.BigIntegerField(blank=True, null=True)),
                ('sample_quota', models.IntegerField(blank=True, null=True)),
                ('match_status', models.CharField(db_index=True, default='ACTIVE', max_length=50)),
                ('match_date', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('last_synced_at', models.DateTimeField(auto_now=True)),
                ('sample_application_record', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='product_matches', to='tiktok.newsampleapplication')),
                ('campaign_product_record', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='sample_matches', to='tiktok.campaignproduct')),
            ],
            options={
                'db_table': 'tiktok_sample_product_matches',
            },
        ),
        migrations.AddIndex(
            model_name='sampleproductmatch',
            index=models.Index(fields=['creator', 'discord_id'], name='tiktok_samp_creator_b8e8c5_idx'),
        ),
        migrations.AddIndex(
            model_name='sampleproductmatch',
            index=models.Index(fields=['sample_product_id', 'product_id'], name='tiktok_samp_sample__c8a9b4_idx'),
        ),
        migrations.AddIndex(
            model_name='sampleproductmatch',
            index=models.Index(fields=['campaign_id', 'match_status'], name='tiktok_samp_campaig_7f2e1d_idx'),
        ),
        migrations.AddIndex(
            model_name='sampleproductmatch',
            index=models.Index(fields=['shop_name', 'is_available'], name='tiktok_samp_shop_na_a3f4b2_idx'),
        ),
        migrations.AddIndex(
            model_name='sampleproductmatch',
            index=models.Index(fields=['match_date', 'match_status'], name='tiktok_samp_match_d_e5c6d7_idx'),
        ),
        migrations.AddIndex(
            model_name='sampleproductmatch',
            index=models.Index(fields=['last_synced_at'], name='tiktok_samp_last_sy_f8a9b0_idx'),
        ),
        migrations.AddConstraint(
            model_name='sampleproductmatch',
            constraint=models.UniqueConstraint(fields=('sample_application_id', 'product_id'), name='tiktok_sampleproductmatch_sample_application_id_product_id_uniq'),
        ),
    ]
