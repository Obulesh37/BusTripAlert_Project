import json
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.geography.models import BusStop
from apps.operators.models import OperatorProfile
from apps.routes.models import Route, RouteStop


DATA_DIR = Path(__file__).resolve().parents[4] / 'data' / 'routes'


class Command(BaseCommand):
    help = 'Import sourced route candidates without verification or approval.'

    def add_arguments(self, parser):
        parser.add_argument('path', nargs='?', default=str(DATA_DIR))
        parser.add_argument(
            '--geography-path',
            default=str(Path(__file__).resolve().parents[4] / 'data' / 'geography'),
        )
        parser.add_argument(
            '--operator-license-number',
            help='Explicitly assign imported routes to this approved operator.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        data_dir = Path(options['path']).resolve()
        data = {}
        for filename in ('routes.json', 'route_stops.json'):
            path = data_dir / filename
            if not path.is_file():
                raise CommandError(f'Missing route data file: {path}')
            try:
                with path.open('r', encoding='utf-8-sig') as handle:
                    data[filename] = json.load(handle)
            except json.JSONDecodeError as exc:
                raise CommandError(f'{filename}: invalid JSON: {exc}') from exc

        call_command(
            'validate_route_data',
            str(data_dir),
            '--geography-path',
            options['geography_path'],
            verbosity=0,
        )
        operator = None
        if options['operator_license_number']:
            operator = OperatorProfile.objects.select_related('user').filter(
                license_number=options['operator_license_number'].strip(),
                approval_status=OperatorProfile.ApprovalStatus.APPROVED,
                user__is_active=True,
                user__role='OPERATOR',
            ).first()
            if operator is None:
                raise CommandError(
                    'The requested operator license must match an active, approved operator.'
                )

        counts = {'created': 0, 'updated': 0, 'skipped': 0, 'failed': 0}
        routes = {}
        stops_by_route = {}
        for row in data['route_stops.json']:
            stops_by_route.setdefault(row['route_unique_identifier'], []).append(row)

        for row in data['routes.json']:
            defaults = {
                'unique_identifier': row['unique_identifier'],
                'name': row['name'],
                'origin': row['origin'],
                'destination': row['destination'],
                'distance_km': row.get('distance_km'),
                'estimated_duration_minutes': row.get('estimated_duration_minutes'),
                'approval_status': Route.ApprovalStatus.PENDING,
                'verification_status': 'UNVERIFIED',
                'provenance': row['provenance'],
                'provenance_name': row['provenance_name'],
                'verification_notes': (
                    f"Source accessed {row['source_accessed']}. "
                    f"{row['verification_notes']}"
                ),
                'geometry': row.get('geometry') or {},
                'geometry_provenance': row.get('geometry_provenance', ''),
                'geometry_source_name': row.get('geometry_source_name', ''),
                'is_active': True,
            }
            existing_route = Route.objects.filter(
                unique_identifier=row['unique_identifier'],
            ).first()
            if operator is not None:
                if existing_route and existing_route.operator_id not in (None, operator.pk):
                    raise CommandError(
                        f"Route {row['unique_identifier']} is already assigned to another operator."
                    )
                if existing_route and existing_route.operator_id is None:
                    if self._has_admin_decision(existing_route):
                        raise CommandError(
                            f"Route {row['unique_identifier']} has administrator decisions; "
                            'ownership cannot be assigned by import.'
                        )
                    if existing_route.schedules.exists():
                        raise CommandError(
                            f"Route {row['unique_identifier']} is already used by journeys; "
                            'ownership cannot be changed by import.'
                        )
                defaults['operator'] = operator
            route, result = self._candidate(
                Route,
                {'unique_identifier': row['unique_identifier']},
                defaults,
            )
            routes[row['unique_identifier']] = route
            counts[result] += 1

        for unique_identifier, route_rows in stops_by_route.items():
            route_rows.sort(key=lambda item: item['sequence'])
            route = routes[unique_identifier]
            route_stops = []
            for row in route_rows:
                matches = BusStop.objects.filter(code__iexact=row['geography_stop_code'])
                if matches.count() > 1:
                    raise CommandError(
                        f"Route {unique_identifier}: bus-stop code "
                        f"{row['geography_stop_code']} is ambiguous in the database."
                    )
                geography_stop = matches.first()
                if geography_stop is None:
                    raise CommandError(
                        f"Route {unique_identifier}: geography stop "
                        f"{row['geography_stop_code']} has not been imported."
                    )
                defaults = {
                    'geography_stop': geography_stop,
                    'name': geography_stop.name,
                    'latitude': geography_stop.latitude,
                    'longitude': geography_stop.longitude,
                    'gps_status': 'UNKNOWN',
                    'gps_provenance': geography_stop.gps_provenance,
                    'gps_source_name': geography_stop.gps_source_name,
                    'is_verified': False,
                    'verified_by': None,
                    'verified_at': None,
                    'verification_status': 'UNVERIFIED',
                    'provenance': row['provenance'],
                    'provenance_name': row['provenance_name'],
                    'verification_notes': (
                        f"Source accessed {row['source_accessed']}. "
                        f"{row['verification_notes']}"
                    ),
                    'is_boarding_point': bool(row.get('is_boarding_point', True)),
                    'estimated_arrival_offset_minutes': int(
                        row.get('estimated_arrival_offset_minutes', 0)
                    ),
                    'is_active': True,
                }
                route_stop, result = self._candidate(
                    RouteStop,
                    {'route': route, 'sequence': row['sequence']},
                    defaults,
                )
                counts[result] += 1
                route_stops.append(route_stop)

            if len(route_stops) >= 2 and not self._has_admin_decision(route):
                first = route_stops[0].geography_stop
                last = route_stops[-1].geography_stop
                route.origin_stop = first
                route.destination_stop = last
                route.save(update_fields=['origin_stop', 'destination_stop', 'updated_at'])

        self.stdout.write(self.style.SUCCESS(
            'Route import complete: '
            f"{counts['created']} created, {counts['updated']} updated, "
            f"{counts['skipped']} skipped (unchanged or administrator-controlled), "
            f"{counts['failed']} failed. All imported candidates remain unverified and unapproved."
        ))

    @staticmethod
    def _candidate(model, lookup, defaults):
        obj = model.objects.filter(**lookup).first()
        if obj is None:
            return model.objects.create(**defaults), 'created'
        if Command._has_admin_decision(obj):
            return obj, 'skipped'
        changed = any(getattr(obj, field) != value for field, value in defaults.items())
        if not changed:
            return obj, 'skipped'
        for field, value in defaults.items():
            setattr(obj, field, value)
        obj.save()
        return obj, 'updated'

    @staticmethod
    def _has_admin_decision(obj):
        if isinstance(obj, Route):
            return bool(
                obj.verified_by_id
                or obj.verified_at
                or obj.approval_status in (
                    Route.ApprovalStatus.APPROVED,
                    Route.ApprovalStatus.REJECTED,
                )
                or not obj.is_active
            )
        return bool(
            obj.is_verified
            or obj.verified_by_id
            or obj.verified_at
            or obj.verification_status in ('VERIFIED', 'REJECTED')
            or not obj.is_active
        )
