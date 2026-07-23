# Generated migration to add description field to Category model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0004_remove_customuser_address_remove_customuser_location_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='category',
            name='description',
            field=models.TextField(blank=True, help_text='Detailed description of this product category for SEO and user guidance', null=True),
        ),
    ]
