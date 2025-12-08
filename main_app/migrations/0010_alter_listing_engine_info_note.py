# Generated manually for engine_info_note null=True update

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('main_app', '0009_favorite'),
    ]

    operations = [
        migrations.AlterField(
            model_name='listing',
            name='engine_info_note',
            field=models.TextField(blank=True, null=True),
        ),
    ]

