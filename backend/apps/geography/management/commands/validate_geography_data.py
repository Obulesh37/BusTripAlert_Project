import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError as DjangoValidationError


DATA_DIR = Path(__file__).resolve().parents[4] / 'data' / 'geography'
FILES = (
    'countries.json', 'states.json', 'districts.json', 'cities.json',
    'towns.json', 'villages.json', 'localities.json', 'bus_stops.json',
)


class Command(BaseCommand):
    help = 'Validate Stage 3 geography JSON source files without changing the database.'

    def add_arguments(self, parser):
        parser.add_argument('path', nargs='?', default=str(DATA_DIR))

    def handle(self, *args, **options):
        data_dir = Path(options['path']).resolve()
        data = {}
        for filename in FILES:
            path = data_dir / filename
            if not path.is_file():
                raise CommandError(f'Missing geography data file: {path}')
            try:
                with path.open('r', encoding='utf-8-sig') as handle:
                    records = json.load(handle)
            except json.JSONDecodeError as exc:
                raise CommandError(f'{filename}: invalid JSON: {exc}') from exc
            if not isinstance(records, list):
                raise CommandError(f'{filename}: top-level JSON value must be a list.')
            data[filename] = records

        parent_specs = {
            'states.json': ('country_id', 'countries.json'),
            'districts.json': ('state_id', 'states.json'),
            'cities.json': ('district_id', 'districts.json'),
            'towns.json': ('district_id', 'districts.json'),
            'villages.json': ('district_id', 'districts.json'),
            'localities.json': ('city_id', None),
            'bus_stops.json': ('city_id', None),
        }
        ids = {}
        identities = {}
        all_ids = set()
        count = 0
        for filename, records in data.items():
            record_ids = set()
            record_identities = set()
            for index, record in enumerate(records, start=1):
                label = f'{filename} record {index}'
                if not isinstance(record, dict):
                    raise CommandError(f'{label}: must be an object.')
                record_id = record.get('id')
                if not isinstance(record_id, str) or not record_id.strip():
                    raise CommandError(f'{label}: stable string id is required.')
                record_id = record_id.strip()
                if record_id in record_ids:
                    raise CommandError(f'{label}: duplicate id {record_id!r}.')
                if record_id in all_ids:
                    raise CommandError(f'{label}: id {record_id!r} is not globally unique.')
                record_ids.add(record_id)
                all_ids.add(record_id)
                if not str(record.get('name', '')).strip():
                    raise CommandError(f'{label}: name is required.')
                if filename in ('countries.json', 'states.json', 'bus_stops.json') and not str(
                    record.get('code', '')
                ).strip():
                    raise CommandError(f'{label}: stable code is required.')
                if record.get('verification_status') != 'UNVERIFIED':
                    raise CommandError(f'{label}: verification_status must be UNVERIFIED.')
                if record.get('is_verified') not in (None, False):
                    raise CommandError(f'{label}: imported geography must not be verified.')

                required = ('provenance', 'provenance_name', 'verification_notes',
                            'source_accessed', 'source_license')
                missing = [field for field in required if not str(record.get(field, '')).strip()]
                if missing:
                    raise CommandError(f'{label}: missing {", ".join(missing)}.')
                self._validate_url(record['provenance'], label, 'provenance')
                if 'source_accessed' in record:
                    try:
                        date.fromisoformat(record['source_accessed'])
                    except (TypeError, ValueError) as exc:
                        raise CommandError(
                            f'{label}: source_accessed must be an ISO date (YYYY-MM-DD).'
                        ) from exc

                parent = parent_specs.get(filename)
                if parent:
                    parent_field, parent_filename = parent
                    parent_id = record.get(parent_field)
                    if not isinstance(parent_id, str) or not parent_id.strip():
                        raise CommandError(f'{label}: {parent_field} is required.')
                    if parent_filename:
                        if parent_id not in {row.get('id') for row in data[parent_filename]
                                             if isinstance(row, dict)}:
                            raise CommandError(
                                f'{label}: unknown {parent_field} {parent_id!r}.'
                            )
                if filename in ('localities.json', 'bus_stops.json'):
                    city_id = record.get('city_id')
                    valid_cities = {
                        row.get('id')
                        for city_file in ('cities.json', 'towns.json', 'villages.json')
                        for row in data[city_file]
                        if isinstance(row, dict)
                    }
                    if not isinstance(city_id, str) or city_id not in valid_cities:
                        raise CommandError(f'{label}: city_id must reference a city dataset record.')
                if filename == 'bus_stops.json' and record.get('locality_id'):
                    locality_ids = {row.get('id') for row in data['localities.json']
                                    if isinstance(row, dict)}
                    if record['locality_id'] not in locality_ids:
                        raise CommandError(f'{label}: unknown locality_id {record["locality_id"]!r}.')
                    locality = next(row for row in data['localities.json']
                                    if row.get('id') == record['locality_id'])
                    if locality.get('city_id') != record['city_id']:
                        raise CommandError(f'{label}: locality_id belongs to a different city.')
                if filename in ('cities.json', 'towns.json', 'villages.json'):
                    expected_kind = {
                        'cities.json': 'CITY',
                        'towns.json': 'TOWN',
                        'villages.json': 'VILLAGE',
                    }[filename]
                    if record.get('kind', expected_kind) != expected_kind:
                        raise CommandError(f'{label}: kind must be {expected_kind}.')
                if filename == 'localities.json' and record.get('kind', 'LOCALITY') not in {
                    'LOCALITY', 'AREA', 'COLONY', 'NEIGHBORHOOD',
                }:
                    raise CommandError(f'{label}: invalid locality kind.')

                code = str(record.get('code', '')).strip().casefold()
                parent_value = ''
                if filename in ('districts.json',):
                    parent_value = str(record['state_id']).casefold()
                elif filename in ('cities.json', 'towns.json', 'villages.json'):
                    parent_value = str(record['district_id']).casefold()
                elif filename == 'localities.json':
                    parent_value = str(record['city_id']).casefold()
                elif filename == 'bus_stops.json':
                    parent_value = str(record['city_id']).casefold()
                identity = (
                    ('code', code) if code and filename in ('countries.json', 'states.json')
                    else ('stop_code', code, parent_value) if code and filename == 'bus_stops.json'
                    else ('name', str(record['name']).strip().casefold(), parent_value)
                )
                if identity in record_identities:
                    raise CommandError(f'{label}: duplicate geography record {identity!r}.')
                record_identities.add(identity)
                if 'latitude' in record or 'longitude' in record:
                    self._validate_coordinates(record, label)
                    if record.get('latitude') is not None:
                        for field in ('gps_provenance', 'gps_source_name'):
                            if not str(record.get(field, '')).strip():
                                raise CommandError(f'{label}: coordinates require {field}.')
                        self._validate_url(record['gps_provenance'], label, 'gps_provenance')
                count += 1
            ids[filename] = record_ids
            identities[filename] = record_identities

        self.stdout.write(self.style.SUCCESS(
            f'Validated {count} geography source records in {data_dir}.'
        ))

    @staticmethod
    def _validate_url(value, label, field):
        try:
            URLValidator(schemes=['http', 'https'])(value)
        except DjangoValidationError as exc:
            raise CommandError(f'{label}: {field} must be a valid HTTP(S) URL.') from exc

    @staticmethod
    def _validate_coordinates(record, label):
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
        if (
            not lat.is_finite()
            or not lon.is_finite()
            or not (-90 <= lat <= 90)
            or not (-180 <= lon <= 180)
        ):
            raise CommandError(f'{label}: coordinates are outside valid latitude/longitude ranges.')
