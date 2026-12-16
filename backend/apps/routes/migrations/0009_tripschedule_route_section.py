from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('routes', '0008_route_destination_stop_route_origin_stop'),
    ]

    operations = [
        migrations.AddField(
            model_name='tripschedule',
            name='boarding_stop',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='boarding_schedules', to='routes.routestop'),
        ),
        migrations.AddField(
            model_name='tripschedule',
            name='destination_stop',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='destination_schedules', to='routes.routestop'),
        ),
        migrations.AddConstraint(
            model_name='tripschedule',
            constraint=models.UniqueConstraint(fields=('bus', 'route', 'boarding_stop', 'destination_stop', 'departure_at'), name='uniq_bus_route_section_departure'),
        ),
    ]
