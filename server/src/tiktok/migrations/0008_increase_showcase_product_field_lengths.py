# Generated migration to increase field lengths for ShowcaseProduct model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0007_add_showcase_product_model'),
    ]

    operations = [
        migrations.AlterField(
            model_name='showcaseproduct',
            name='price',
            field=models.CharField(blank=True, help_text="Product price as string (e.g., '$19.99')", max_length=100),
        ),
        migrations.AlterField(
            model_name='showcaseproduct',
            name='status',
            field=models.CharField(blank=True, help_text='Product status in showcase', max_length=100),
        ),
    ]
