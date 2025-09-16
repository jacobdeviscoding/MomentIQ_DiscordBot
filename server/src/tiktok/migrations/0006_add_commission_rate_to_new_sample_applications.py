# Generated manually for adding commission_rate field to NewSampleApplication

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0005_add_new_sample_application_model'),
    ]

    operations = [
        migrations.AddField(
            model_name='newsampleapplication',
            name='commission_rate',
            field=models.IntegerField(blank=True, help_text='Commission rate from showcase products (e.g., 3000 = 30.00%)', null=True),
        ),
    ]
