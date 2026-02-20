# Generated migration for adding referrer_creator_user_id to AuthSession
# and creating CreatorReferral model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0033_add_gmv_tracking_fields'),
    ]

    operations = [
        # Add referrer_creator_user_id to AuthSession
        migrations.AddField(
            model_name='authsession',
            name='referrer_creator_user_id',
            field=models.CharField(
                blank=True,
                db_index=True,
                help_text='Creator user ID of the referrer (for referral tracking)',
                max_length=255,
                null=True,
            ),
        ),
        # Create CreatorReferral model
        migrations.CreateModel(
            name='CreatorReferral',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('status', models.CharField(
                    choices=[('pending', 'Pending'), ('completed', 'Completed'), ('expired', 'Expired')],
                    default='pending',
                    max_length=20
                )),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('expired_at', models.DateTimeField(blank=True, null=True)),
                ('referrer_creator_user_id', models.CharField(
                    db_index=True,
                    help_text='Creator user ID of the referrer (for tracking)',
                    max_length=255
                )),
                ('referred_creator_user_id', models.CharField(
                    blank=True,
                    db_index=True,
                    help_text='Creator user ID of the referred creator',
                    max_length=255,
                    null=True
                )),
                ('auth_session', models.ForeignKey(
                    blank=True,
                    help_text='The auth session used for this referral',
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='referral',
                    to='tiktok.authsession'
                )),
                ('referred', models.ForeignKey(
                    blank=True,
                    help_text='The creator who signed up via the referral link',
                    null=True,
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='referred_by',
                    to='tiktok.ttcreator'
                )),
                ('referrer', models.ForeignKey(
                    help_text='The creator who shared the referral link',
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='referrals_made',
                    to='tiktok.ttcreator'
                )),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
        # Add indexes for CreatorReferral
        migrations.AddIndex(
            model_name='creatorreferral',
            index=models.Index(fields=['referrer', 'status'], name='tiktok_crea_referre_7a8b3c_idx'),
        ),
        migrations.AddIndex(
            model_name='creatorreferral',
            index=models.Index(fields=['referrer_creator_user_id'], name='tiktok_crea_referre_d4e5f6_idx'),
        ),
        migrations.AddIndex(
            model_name='creatorreferral',
            index=models.Index(fields=['status', 'created_at'], name='tiktok_crea_status_1a2b3c_idx'),
        ),
    ]

