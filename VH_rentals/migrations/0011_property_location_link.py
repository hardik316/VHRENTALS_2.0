from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('VH_rentals', '0010_propertymedia_ordering')]
    operations = [
        migrations.AddField(
            model_name='property', name='location_link',
            field=models.URLField(max_length=500, blank=True, default='', help_text='Optional map link for directions'),
        ),
    ]
