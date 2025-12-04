# Generated migration for AuthSession model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0026_add_creator_metrics_fields'),
    ]

    operations = [
        migrations.CreateModel(
            name='AuthSession',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('code', models.CharField(db_index=True, max_length=10, unique=True)),
                ('platform', models.CharField(choices=[('discord', 'Discord'), ('telegram', 'Telegram'), ('web', 'Web'), ('other', 'Other')], default='other', max_length=20)),
                ('platform_user_id', models.CharField(blank=True, help_text='User ID from the platform (e.g., Discord ID)', max_length=100, null=True)),
                ('expires_at', models.DateTimeField()),
                ('used', models.BooleanField(default=False)),
                ('used_at', models.DateTimeField(blank=True, null=True)),
                ('creator', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='auth_sessions', to='tiktok.ttcreator')),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
    ]

