# Generated migration for AffiliateLink model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0015_add_sample_product_match_model'),
    ]

    operations = [
        migrations.CreateModel(
            name='AffiliateLink',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('product_id', models.CharField(db_index=True, max_length=100)),
                ('campaign_id', models.CharField(db_index=True, max_length=100)),
                ('creator', models.CharField(db_index=True, max_length=200)),
                ('discord_id', models.CharField(db_index=True, max_length=100)),
                ('sample_commission_rate', models.IntegerField(blank=True, null=True)),
                ('campaign_commission_rate', models.IntegerField(blank=True, null=True)),
                ('used_commission_rate', models.IntegerField()),
                ('affiliate_link', models.TextField()),
                ('link_id', models.CharField(blank=True, max_length=200, null=True)),
                ('product_name', models.CharField(max_length=1000)),
                ('shop_name', models.CharField(db_index=True, max_length=200)),
                ('category_name', models.CharField(blank=True, max_length=200, null=True)),
                ('lowest_price_amount', models.CharField(blank=True, max_length=50, null=True)),
                ('lowest_price_currency', models.CharField(blank=True, max_length=10, null=True)),
                ('highest_price_amount', models.CharField(blank=True, max_length=50, null=True)),
                ('highest_price_currency', models.CharField(blank=True, max_length=10, null=True)),
                ('link_status', models.CharField(db_index=True, default='ACTIVE', max_length=50)),
                ('generated_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('last_used_at', models.DateTimeField(blank=True, null=True)),
                ('usage_count', models.IntegerField(default=0)),
                ('raw_api_response', models.JSONField(blank=True, null=True)),
                ('sample_product_match', models.ForeignKey(help_text='The sample product match that triggered this link generation', on_delete=django.db.models.deletion.CASCADE, related_name='affiliate_links', to='tiktok.sampleproductmatch')),
            ],
            options={
                'db_table': 'tiktok_affiliate_links',
            },
        ),
        migrations.AddIndex(
            model_name='affiliatelink',
            index=models.Index(fields=['creator', 'discord_id'], name='tiktok_affi_creator_a1b2c3_idx'),
        ),
        migrations.AddIndex(
            model_name='affiliatelink',
            index=models.Index(fields=['product_id', 'campaign_id'], name='tiktok_affi_product_d4e5f6_idx'),
        ),
        migrations.AddIndex(
            model_name='affiliatelink',
            index=models.Index(fields=['shop_name', 'link_status'], name='tiktok_affi_shop_na_g7h8i9_idx'),
        ),
        migrations.AddIndex(
            model_name='affiliatelink',
            index=models.Index(fields=['generated_at', 'link_status'], name='tiktok_affi_generat_j0k1l2_idx'),
        ),
        migrations.AddIndex(
            model_name='affiliatelink',
            index=models.Index(fields=['used_commission_rate'], name='tiktok_affi_used_co_m3n4o5_idx'),
        ),
        migrations.AddIndex(
            model_name='affiliatelink',
            index=models.Index(fields=['last_used_at'], name='tiktok_affi_last_us_p6q7r8_idx'),
        ),
        migrations.AddConstraint(
            model_name='affiliatelink',
            constraint=models.UniqueConstraint(fields=('product_id', 'creator', 'campaign_id'), name='tiktok_affiliatelink_product_id_creator_campaign_id_uniq'),
        ),
    ]
