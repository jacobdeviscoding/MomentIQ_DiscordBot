# Generated migration to remove unnecessary fields from ShowcaseProduct model

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('tiktok', '0008_increase_showcase_product_field_lengths'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='showcaseproduct',
            name='title',
        ),
        migrations.RemoveField(
            model_name='showcaseproduct',
            name='image_url',
        ),
        migrations.RemoveField(
            model_name='showcaseproduct',
            name='price',
        ),
        migrations.RemoveField(
            model_name='showcaseproduct',
            name='status',
        ),
        migrations.RemoveField(
            model_name='showcaseproduct',
            name='shop_name',
        ),
        migrations.RemoveField(
            model_name='showcaseproduct',
            name='shop_id',
        ),
    ]
