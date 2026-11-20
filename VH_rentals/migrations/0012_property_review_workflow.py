from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('VH_rentals','0011_property_location_link'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.AddField(model_name='property', name='review_status', field=models.CharField(choices=[('PENDING','Pending Review'),('APPROVED','Approved'),('REJECTED','Rejected')], default='APPROVED', max_length=10, db_index=True)),
        migrations.AddField(model_name='property', name='reviewed_at', field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name='property', name='reviewed_by', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reviewed_rentals', to=settings.AUTH_USER_MODEL)),
    ]
