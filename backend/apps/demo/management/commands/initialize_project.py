from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection
from django.db.utils import OperationalError

from apps.geography.models import BusStop, Country, District, Locality, State, City
from apps.routes.models import Route


class Command(BaseCommand):
    help = 'Initialize a fresh local database with migrations and repeat-safe shared data.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-demo-geography',
            action='store_true',
            help='Skip loading the tracked, explicitly unverified CSV geography candidates.',
        )

    def handle(self, *args, **options):
        try:
            connection.ensure_connection()
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
        except OperationalError as exc:
            raise self._command_error('Database connectivity check failed.') from exc

        call_command('migrate', interactive=False, verbosity=1)
        call_command('check', verbosity=1)

        if not options['skip_demo_geography']:
            call_command('import_geography_csv_demo', verbosity=1)

        call_command('validate_geography_data', verbosity=1)
        call_command('validate_route_data', verbosity=1)
        call_command('import_geography_data', verbosity=1)
        call_command('import_route_data', verbosity=1)

        counts = {
            'countries': Country.objects.count(),
            'states': State.objects.count(),
            'districts': District.objects.count(),
            'cities': City.objects.filter(kind=City.LocationKind.CITY).count(),
            'towns': City.objects.filter(kind=City.LocationKind.TOWN).count(),
            'villages': City.objects.filter(kind=City.LocationKind.VILLAGE).count(),
            'localities': Locality.objects.count(),
            'bus_stops': BusStop.objects.count(),
            'verified_bus_stops': BusStop.objects.filter(
                is_active=True,
                is_verified=True,
                verified_by__isnull=False,
            ).count(),
            'routes': Route.objects.count(),
            'approved_routes': Route.objects.filter(
                is_active=True,
                approval_status=Route.ApprovalStatus.APPROVED,
            ).count(),
        }
        self.stdout.write(self.style.SUCCESS(
            'Project initialization complete: '
            + ', '.join(f'{name}={value}' for name, value in counts.items())
            + '. Existing verification and approval decisions were preserved.'
        ))

    @staticmethod
    def _command_error(message):
        from django.core.management.base import CommandError
        return CommandError(message)
