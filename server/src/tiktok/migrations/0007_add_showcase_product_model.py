# Generated manually for adding ShowcaseProduct model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0006_add_commission_rate_to_new_sample_applications'),
    ]

    operations = [
        migrations.CreateModel(
            name='ShowcaseProduct',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('discord_id', models.CharField(help_text='Discord ID of the creator (for easy reference and searching)', max_length=100)),
                ('product_id', models.CharField(help_text='TikTok product ID', max_length=100)),
                ('title', models.CharField(blank=True, help_text='Product title/name', max_length=500)),
                ('commission_rate', models.IntegerField(blank=True, help_text='Commission rate (e.g., 3000 = 30.00%)', null=True)),
                ('collaboration_id', models.CharField(blank=True, help_text='TikTok collaboration ID if this product is part of a collaboration', max_length=100)),
                ('image_url', models.URLField(blank=True, help_text='Product image URL')),
                ('price', models.CharField(blank=True, help_text="Product price as string (e.g., '$19.99')", max_length=50)),
                ('status', models.CharField(blank=True, help_text='Product status in showcase', max_length=50)),
                ('shop_name', models.CharField(blank=True, help_text='Name of the shop selling this product', max_length=255)),
                ('shop_id', models.CharField(blank=True, help_text='TikTok shop ID', max_length=100)),
                ('last_synced_at', models.DateTimeField(auto_now=True, help_text='When this showcase product was last synced from TikTok API')),
                ('sync_run_id', models.CharField(blank=True, help_text='ID of the sync run that created/updated this record', max_length=50)),
                ('creator', models.ForeignKey(help_text='The TikTok creator who owns this showcase product', on_delete=django.db.models.deletion.CASCADE, related_name='showcase_products', to='tiktok.ttcreator')),
            ],
            options={
                'indexes': [
                    models.Index(fields=['discord_id'], name='tiktok_show_discord_b8b8b8_idx'),
                    models.Index(fields=['product_id'], name='tiktok_show_product_c9c9c9_idx'),
                    models.Index(fields=['creator', 'product_id'], name='tiktok_show_creator_d0d0d0_idx'),
                    models.Index(fields=['discord_id', 'product_id'], name='tiktok_show_discord_e1e1e1_idx'),
                ],
            },
        ),
        migrations.AlterUniqueTogether(
            name='showcaseproduct',
            unique_together={('creator', 'product_id')},
        ),
    ]
