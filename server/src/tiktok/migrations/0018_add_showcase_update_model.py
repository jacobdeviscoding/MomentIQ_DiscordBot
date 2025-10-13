# Generated manually for ShowcaseUpdate model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0017_add_showcase_tracking_to_affiliate_links'),
    ]

    operations = [
        migrations.CreateModel(
            name='ShowcaseUpdate',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('creator', models.CharField(db_index=True, help_text='Creator username', max_length=200)),
                ('discord_id', models.CharField(db_index=True, help_text='Discord ID', max_length=100)),
                ('product_id', models.CharField(db_index=True, help_text='TikTok product ID', max_length=100)),
                ('product_name', models.CharField(help_text='Product name', max_length=1000)),
                ('shop_name', models.CharField(db_index=True, help_text='Shop name', max_length=200)),
                ('old_commission_rate', models.IntegerField(blank=True, help_text='Original sample commission rate (e.g., 1500 = 15.00%)', null=True)),
                ('new_commission_rate', models.IntegerField(help_text='New affiliate link commission rate (e.g., 2500 = 25.00%)')),
                ('commission_improvement', models.IntegerField(help_text='Commission rate improvement (new - old)')),
                ('affiliate_link', models.TextField(help_text='The affiliate link used for replacement')),
                ('link_id', models.CharField(blank=True, help_text='Link ID from TikTok API', max_length=200, null=True)),
                ('replacement_status', models.CharField(choices=[('PENDING', 'Pending'), ('IN_PROGRESS', 'In Progress'), ('COMPLETED', 'Completed'), ('FAILED', 'Failed'), ('ROLLED_BACK', 'Rolled Back')], db_index=True, default='COMPLETED', help_text='Status of the showcase replacement process', max_length=50)),
                ('replacement_method', models.CharField(choices=[('AUTOMATIC', 'Automatic (via daily workflow)'), ('MANUAL', 'Manual (via admin/API)'), ('BATCH', 'Batch (via management command)')], default='AUTOMATIC', help_text='How the replacement was triggered', max_length=50)),
                ('replacement_started_at', models.DateTimeField(auto_now_add=True, help_text='When the replacement process started')),
                ('replacement_completed_at', models.DateTimeField(blank=True, help_text='When the replacement was completed', null=True)),
                ('remove_api_success', models.BooleanField(default=False, help_text='Whether remove_the_showcase_product API call succeeded')),
                ('add_api_success', models.BooleanField(default=False, help_text='Whether add_product_to_showcase API call succeeded')),
                ('remove_api_response', models.JSONField(blank=True, default=dict, help_text='Response from remove_the_showcase_product API')),
                ('add_api_response', models.JSONField(blank=True, default=dict, help_text='Response from add_product_to_showcase API')),
                ('error_message', models.TextField(blank=True, help_text='Error message if replacement failed', null=True)),
                ('retry_count', models.IntegerField(default=0, help_text='Number of retry attempts')),
                ('affiliate_link_record', models.ForeignKey(help_text='The affiliate link used for this showcase update', on_delete=django.db.models.deletion.CASCADE, related_name='showcase_updates', to='tiktok.affiliatelink')),
                ('sample_product_match', models.ForeignKey(blank=True, help_text='The sample product match that triggered this update', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='showcase_updates', to='tiktok.sampleproductmatch')),
            ],
            options={
                'db_table': 'tiktok_showcase_updates',
            },
        ),
        migrations.AddIndex(
            model_name='showcaseupdate',
            index=models.Index(fields=['creator', 'discord_id'], name='tiktok_show_creator_8b4c2e_idx'),
        ),
        migrations.AddIndex(
            model_name='showcaseupdate',
            index=models.Index(fields=['product_id', 'replacement_status'], name='tiktok_show_product_c8f9a1_idx'),
        ),
        migrations.AddIndex(
            model_name='showcaseupdate',
            index=models.Index(fields=['replacement_started_at', 'replacement_status'], name='tiktok_show_replace_d4e5b2_idx'),
        ),
        migrations.AddIndex(
            model_name='showcaseupdate',
            index=models.Index(fields=['shop_name', 'replacement_status'], name='tiktok_show_shop_na_f6a7c3_idx'),
        ),
        migrations.AddIndex(
            model_name='showcaseupdate',
            index=models.Index(fields=['new_commission_rate', 'commission_improvement'], name='tiktok_show_new_com_e8d9f4_idx'),
        ),
        migrations.AddIndex(
            model_name='showcaseupdate',
            index=models.Index(fields=['replacement_method', 'replacement_status'], name='tiktok_show_replace_a1b2c5_idx'),
        ),
        migrations.AlterUniqueTogether(
            name='showcaseupdate',
            unique_together={('affiliate_link_record', 'replacement_started_at')},
        ),
    ]
