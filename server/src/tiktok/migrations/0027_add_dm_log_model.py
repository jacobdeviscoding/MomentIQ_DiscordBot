# Generated manually for DM Log tracking

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0026_add_creator_metrics_fields'),
    ]

    operations = [
        migrations.CreateModel(
            name='DMLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('discord_id', models.CharField(db_index=True, help_text='Discord ID of the recipient', max_length=100)),
                ('creator', models.CharField(blank=True, db_index=True, help_text='Creator username (if available)', max_length=200, null=True)),
                ('dm_type', models.CharField(
                    choices=[
                        ('SHOWCASE_UPDATE', 'Showcase Update'),
                        ('SAMPLE_APPLICATION', 'Sample Application'),
                        ('MANUAL', 'Manual/Test'),
                        ('OTHER', 'Other'),
                    ],
                    db_index=True,
                    default='OTHER',
                    max_length=50,
                )),
                ('status', models.CharField(
                    choices=[
                        ('SENT', 'Sent Successfully'),
                        ('FAILED', 'Failed'),
                        ('QUEUED', 'Queued'),
                        ('PROCESSED', 'Processed from Queue'),
                        ('RATE_LIMITED', 'Rate Limited'),
                    ],
                    db_index=True,
                    default='SENT',
                    max_length=50,
                )),
                ('embed_title', models.CharField(blank=True, help_text='Title of the embed', max_length=500, null=True)),
                ('embed_description', models.TextField(blank=True, help_text='Description of the embed', null=True)),
                ('embed_content', models.JSONField(blank=True, default=dict, help_text='Full embed JSON content')),
                ('error_message', models.TextField(blank=True, help_text='Error message if DM failed', null=True)),
                ('queued_at', models.DateTimeField(blank=True, help_text='When the DM was queued', null=True)),
                ('processed_at', models.DateTimeField(blank=True, help_text='When the DM was processed from queue', null=True)),
                ('retry_count', models.IntegerField(default=0, help_text='Number of retry attempts')),
                ('triggered_by', models.CharField(blank=True, help_text="What triggered this DM (e.g., 'cron_job', 'manual', 'api')", max_length=100, null=True)),
                ('batch_id', models.CharField(blank=True, db_index=True, help_text='Batch ID for grouping related DMs', max_length=100, null=True)),
                ('showcase_update', models.ForeignKey(
                    blank=True,
                    help_text='Related showcase update (if applicable)',
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='dm_logs',
                    to='tiktok.showcaseupdate',
                )),
            ],
            options={
                'db_table': 'tiktok_dm_logs',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='dmlog',
            index=models.Index(fields=['discord_id', 'status'], name='tiktok_dm_l_discord_7e3a3f_idx'),
        ),
        migrations.AddIndex(
            model_name='dmlog',
            index=models.Index(fields=['dm_type', 'status'], name='tiktok_dm_l_dm_type_5c8b2a_idx'),
        ),
        migrations.AddIndex(
            model_name='dmlog',
            index=models.Index(fields=['created_at', 'status'], name='tiktok_dm_l_created_8d2e1c_idx'),
        ),
        migrations.AddIndex(
            model_name='dmlog',
            index=models.Index(fields=['batch_id', 'status'], name='tiktok_dm_l_batch_i_4a7c2d_idx'),
        ),
    ]

