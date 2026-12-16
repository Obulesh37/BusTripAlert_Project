import json
from decimal import Decimal
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.geography.models import BusStop, City, Country, District, Locality, State


DATA_DIR = Path(__file__).resolve().parents[4] / 'data' / 'geography'
FILES = (
    'countries.json', 'states.json', 'districts.json', 'cities.json',
    'towns.json', 'villages.json', 'localities.json', 'bus_stops.json',
)


class Command(BaseCommand):
    help = 'Import sourced Stage 3 geography candidates without verification.'

    def add_arguments(self, parser):
        parser.add_argument('path', nargs='?', default=str(DATA_DIR))

    @transaction.atomic
    def handle(self, *args, **options):
        data_dir = Path(options['path']).resolve()
        data = {}
        for filename in FILES:
            path = data_dir / filename
            if not path.is_file():
                raise CommandError(f'Missing geography data file: {path}')
            try:
                with path.open('r', encoding='utf-8-sig') as handle:
                    data[filename] = json.load(handle)
            except json.JSONDecodeError as exc:
                raise CommandError(f'{filename}: invalid JSON: {exc}') from exc

        call_command('validate_geography_data', str(data_dir), verbosity=0)
        counts = {'created': 0, 'updated': 0, 'skipped': 0, 'failed': 0}
        objects = {}

        for row in data['countries.json']:
            obj, result = self._candidate(
                Country,
                {'code__iexact': row['code']},
                row,
                fallback_lookup={'name__iexact': row['name']},
            )
            counts[result] += 1
            objects[row['id']] = obj

        for row in data['states.json']:
            country = objects[row['country_id']]
            obj, result = self._candidate(
                State,
                {'code__iexact': row['code']},
                row,
                extra={'country': country},
                fallback_lookup={'name__iexact': row['name']},
            )
            counts[result] += 1
            objects[row['id']] = obj

        for row in data['districts.json']:
            state = objects[row['state_id']]
            obj, result = self._candidate(
                District,
                {'state': state, 'name__iexact': row['name']},
                row,
                extra={'state': state},
            )
            counts[result] += 1
            objects[row['id']] = obj

        city_files = (
            ('cities.json', City.LocationKind.CITY),
            ('towns.json', City.LocationKind.TOWN),
            ('villages.json', City.LocationKind.VILLAGE),
        )
        for filename, kind in city_files:
            for row in data[filename]:
                district = objects[row['district_id']]
                obj, result = self._candidate(
                    City,
                    {'district': district, 'name__iexact': row['name'], 'kind': kind},
                    row,
                    extra={'district': district, 'kind': kind},
                )
                counts[result] += 1
                objects[row['id']] = obj

        for row in data['localities.json']:
            city = objects[row['city_id']]
            kind = row.get('kind', Locality.LocalityKind.LOCALITY)
            obj, result = self._candidate(
                Locality,
                {'city': city, 'name__iexact': row['name'], 'kind': kind},
                row,
                extra={'city': city, 'kind': kind},
            )
            counts[result] += 1
            objects[row['id']] = obj

        for row in data['bus_stops.json']:
            city = objects[row['city_id']]
            locality = objects.get(row.get('locality_id'))
            lookup = (
                {'city': city, 'code__iexact': row['code']}
                if row.get('code')
                else {'city': city, 'name__iexact': row['name']}
            )
            extra = {
                'city': city,
                'locality': locality,
                'code': row.get('code', ''),
                'is_pickup': False,
                'is_approved_pickup': False,
            }
            obj, result = self._candidate(BusStop, lookup, row, extra=extra)
            counts[result] += 1
            objects[row['id']] = obj

        self.stdout.write(self.style.SUCCESS(
            'Geography import complete: '
            f"{counts['created']} created, {counts['updated']} updated, "
            f"{counts['skipped']} skipped (unchanged or administrator-controlled), "
            f"{counts['failed']} failed. All imported candidates remain unverified."
        ))

    @staticmethod
    def _candidate(model, lookup, row, extra=None, fallback_lookup=None):
        defaults = {
            'name': row['name'],
            'is_active': True,
            'is_verified': False,
            'source_type': row.get('source_type', ''),
            'provenance': row['provenance'],
            'provenance_name': row['provenance_name'],
            'verification_notes': (
                f"Source accessed {row['source_accessed']}. "
                f"{row['verification_notes']}"
            ),
            'rejection_reason': '',
        }
        if model in (Country, State, BusStop) and row.get('code'):
            defaults['code'] = row['code']
        if 'latitude' in row:
            latitude = row.get('latitude')
            longitude = row.get('longitude')
            if latitude is not None:
                places = model._meta.get_field('latitude').decimal_places
                quantum = Decimal('1').scaleb(-places)
                latitude = Decimal(str(latitude)).quantize(quantum)
                longitude = Decimal(str(longitude)).quantize(quantum)
            defaults.update({
                'latitude': latitude,
                'longitude': longitude,
                'gps_provenance': row.get('gps_provenance', ''),
                'gps_source_name': row.get('gps_source_name', ''),
            })
        if extra:
            defaults.update(extra)

        obj = model.objects.filter(**lookup).first()
        if obj is None and fallback_lookup:
            obj = model.objects.filter(**fallback_lookup).first()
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
        return bool(
            obj.is_verified
            or obj.verified_by_id
            or obj.verified_at
            or obj.rejection_reason.strip()
            or not obj.is_active
            or (isinstance(obj, BusStop) and obj.is_approved_pickup)
        )
