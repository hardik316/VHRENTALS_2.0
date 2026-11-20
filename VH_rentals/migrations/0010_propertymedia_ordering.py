from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('VH_rentals', '0009_auto_20261120_1304')]
    operations = [
        migrations.AlterModelOptions(name='propertymedia', options={'ordering': ('-is_poster', 'id')}),
    ]
