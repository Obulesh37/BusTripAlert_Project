import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import URLValidator


DATA_DIR = Path(__file__).resolve().parents[4] / 'data' / 'routes'
GEOGRAPHY_DIR = Path(__file__).resolve().parents[4] / 'data' / 'geography'


class Command(BaseCommand):
    help = 'Validate route candidates and source references without changing the database.'

    def add_arguments(self, parser):
        parser.add_argument('path', nargs='?', default=str(DATA_DIR))
        parser.add_argument('--geography-path', default=str(GEOGRAPHY_DIR))

    def handle(self, *args, **options):
        data_dir = Path(options['path']).resolve()
        geography_dir = Path(options['geography_path']).resolve()
        records = {
            filename: self._read_list(data_dir / filename)
            for filename in ('routes.json', 'route_stops.json')
        }
        geography_stops = self._read_list(geography_dir / 'bus_stops.json')
        geography_cities = {}
        for filename in ('cities.json', 'towns.json', 'villages.json'):
            geography_cities.update({
                row['id']: row for row in self._read_list(geography_dir / filename)
            })

        route_ids = set()
        routes = {}
        for index, route in enumerate(records['routes.json'], start=1):
            label = f'routes.json record {index}'
            if not isinstance(route, dict):
                raise CommandError(f'{label}: must be an object.')
            route_id = route.get('unique_identifier')
            if not isinstance(route_id, str) or not route_id.strip():
                raise CommandError(f'{label}: stable unique_identifier is required.')
            route_id = route_id.strip()
            if route_id in route_ids:
                raise CommandError(f'{label}: duplicate unique_identifier {route_id!r}.')
            route_ids.add(route_id)
            routes[route_id] = route
            for field in ('name', 'origin', 'destination'):
                if not str(route.get(field, '')).strip():
                    raise CommandError(f'{label}: {field} is required.')
            if route['origin'].strip().casefold() == route['destination'].strip().casefold():
                raise CommandError(f'{label}: origin and destination must be different.')
            self._validate_source(route, label)
            if route.get('approval_status') == 'APPROVED' or route.get('verified_by'):
                raise CommandError(f'{label}: source files must not mark routes verified or approved.')
            self._validate_geometry(route, label)

        stop_codes = {}
        for index, stop in enumerate(geography_stops, start=1):
            if not isinstance(stop, dict):
                raise CommandError(f'bus_stops.json record {index}: must be an object.')
            code = stop.get('code')
            if not isinstance(code, str) or not code.strip():
                raise CommandError(f'bus_stops.json record {index}: stable code is required.')
            normalized = code.strip().casefold()
            if normalized in stop_codes:
                raise CommandError(f'bus_stops.json: duplicate stop code {code!r}.')
            stop_codes[normalized] = stop

        stop_sequences = {}
        stop_refs = {}
        for index, stop in enumerate(records['route_stops.json'], start=1):
            label = f'route_stops.json record {index}'
            if not isinstance(stop, dict):
                raise CommandError(f'{label}: must be an object.')
            route_id = stop.get('route_unique_identifier')
            if route_id not in route_ids:
                raise CommandError(f'{label}: unknown route_unique_identifier {route_id!r}.')
            if isinstance(stop.get('sequence'), bool) or not isinstance(stop.get('sequence'), int) or stop['sequence'] < 1:
                raise CommandError(f'{label}: sequence must be a positive integer.')
            stop_code = stop.get('geography_stop_code')
            if not isinstance(stop_code, str) or not stop_code.strip():
                raise CommandError(f'{label}: stable geography_stop_code is required.')
            normalized_code = stop_code.strip().casefold()
            if normalized_code not in stop_codes:
                raise CommandError(
                    f'{label}: geography_stop_code {stop_code!r} is not in bus_stops.json.'
                )
            self._validate_source(stop, label)
            if stop.get('is_verified') not in (None, False) or stop.get('verification_status', 'UNVERIFIED') != 'UNVERIFIED':
                raise CommandError(f'{label}: route stops must remain unverified.')
            self._validate_coordinates(stop, label)
            stop_sequences.setdefault(route_id, []).append(stop['sequence'])
            stop_refs.setdefault(route_id, []).append(normalized_code)

        eligible_count = 0
        incomplete = []
        for route_id, route in routes.items():
            sequences = stop_sequences.get(route_id, [])
            references = stop_refs.get(route_id, [])
            if len(references) != len(set(references)):
                raise CommandError(f'route_stops.json: route {route_id} contains duplicate bus stops.')
            if sorted(sequences) != list(range(1, len(sequences) + 1)):
                raise CommandError(
                    f'route_stops.json: route {route_id} sequences must be contiguous from 1.'
                )
            if sequences:
                ordered_refs = [
                    code for _, code in sorted(zip(sequences, references))
                ]
                first_stop = stop_codes[ordered_refs[0]]
                last_stop = stop_codes[ordered_refs[-1]]
                first_city = geography_cities.get(first_stop.get('city_id'), {})
                last_city = geography_cities.get(last_stop.get('city_id'), {})
                if first_city and first_city['name'].strip().casefold() != route['origin'].strip().casefold():
                    raise CommandError(f'route {route_id}: first stop city does not match origin.')
                if last_city and last_city['name'].strip().casefold() != route['destination'].strip().casefold():
                    raise CommandError(f'route {route_id}: final stop city does not match destination.')
            if len(sequences) >= 15 and len(sequences) - 2 >= 13:
                eligible_count += 1
            else:
                incomplete.append(
                    f'{route_id}: {len(sequences)} stops; requires 15 total and 13 intermediate stops'
                )

        self.stdout.write(self.style.SUCCESS(
            f"Validated {len(route_ids)} route candidates and "
            f"{len(records['route_stops.json'])} route-stop records; "
            f"{eligible_count} candidates meet the stop-count threshold."
        ))
        if incomplete:
            self.stdout.write(self.style.WARNING(
                'Incomplete candidates remain importable as unapproved records: '
                + '; '.join(incomplete)
            ))

    @staticmethod
    def _read_list(path):
        if not path.is_file():
            raise CommandError(f'Missing data file: {path}')
        try:
            with path.open('r', encoding='utf-8-sig') as handle:
                value = json.load(handle)
        except json.JSONDecodeError as exc:
            raise CommandError(f'{path.name}: invalid JSON: {exc}') from exc
        if not isinstance(value, list):
            raise CommandError(f'{path.name}: top-level JSON value must be a list.')
        return value

    @classmethod
    def _validate_source(cls, record, label):
        for field in ('provenance', 'provenance_name', 'verification_notes',
                      'source_accessed', 'source_license'):
            if not str(record.get(field, '')).strip():
                raise CommandError(f'{label}: {field} is required.')
        cls._validate_url(record['provenance'], label, 'provenance')
        try:
            date.fromisoformat(record['source_accessed'])
        except (TypeError, ValueError) as exc:
            raise CommandError(
                f'{label}: source_accessed must be an ISO date (YYYY-MM-DD).'
            ) from exc

    @staticmethod
    def _validate_url(value, label, field):
        try:
            URLValidator(schemes=['http', 'https'])(value)
        except DjangoValidationError as exc:
            raise CommandError(f'{label}: {field} must be a valid HTTP(S) URL.') from exc

    @classmethod
    def _validate_coordinates(cls, record, label):
        latitude = record.get('latitude')
        longitude = record.get('longitude')
        if (latitude is None) != (longitude is None):
            raise CommandError(f'{label}: latitude and longitude must be supplied together.')
        if latitude is None:
            return
        try:
            lat = Decimal(str(latitude))
            lon = Decimal(str(longitude))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise CommandError(f'{label}: coordinates must be decimal numbers.') from exc
        if not lat.is_finite() or not lon.is_finite() or not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
            raise CommandError(f'{label}: coordinates are outside valid latitude/longitude ranges.')
        if 'gps_provenance' not in record or 'gps_source_name' not in record:
            raise CommandError(f'{label}: coordinates require GPS provenance and source name.')
        cls._validate_url(record['gps_provenance'], label, 'gps_provenance')

    @classmethod
    def _validate_geometry(cls, route, label):
        geometry = route.get('geometry')
        if not geometry:
            return
        if not isinstance(geometry, dict) or geometry.get('type') != 'LineString':
            raise CommandError(f'{label}: geometry must be a GeoJSON LineString.')
        if not route.get('geometry_provenance') or not route.get('geometry_source_name'):
            raise CommandError(f'{label}: geometry requires named source evidence.')
        cls._validate_url(route['geometry_provenance'], label, 'geometry_provenance')
        coordinates = geometry.get('coordinates')
        if not isinstance(coordinates, list) or len(coordinates) < 2:
            raise CommandError(f'{label}: LineString needs at least two coordinates.')
        for point in coordinates:
            if (
                not isinstance(point, list)
                or len(point) != 2
                or isinstance(point[0], bool)
                or isinstance(point[1], bool)
            ):
                raise CommandError(f'{label}: invalid longitude/latitude point.')
            cls._validate_coordinates(
                {'latitude': point[1], 'longitude': point[0],
                 'gps_provenance': route['geometry_provenance'],
                 'gps_source_name': route['geometry_source_name']},
                label,
            )
