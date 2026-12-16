from django.utils import timezone
from rest_framework import serializers

from apps.geography.models import BusStop
from apps.routes.models import Route, RouteStop, TripSchedule


class RouteStopSerializer(serializers.ModelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:
            fields['sequence'].read_only = True
        return fields

    class Meta:
        model = RouteStop
        fields = (
            'id',
            'route',
            'geography_stop',
            'name',
            'sequence',
            'latitude',
            'longitude',
            'gps_status',
            'gps_provenance',
            'gps_source_name',
            'is_verified',
            'verified_by',
            'verified_at',
            'verification_status',
            'provenance',
            'provenance_name',
            'verification_notes',
            'is_boarding_point',
            'estimated_arrival_offset_minutes',
            'is_active',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id', 'route', 'created_at', 'updated_at',
            'name', 'latitude', 'longitude', 'gps_status', 'gps_provenance',
            'gps_source_name',
            'is_verified', 'verified_by', 'verified_at', 'verification_status',
            'provenance', 'provenance_name', 'verification_notes',
        )

    def validate(self, attrs):
        geography_stop = attrs.get(
            'geography_stop',
            getattr(self.instance, 'geography_stop', None),
        )
        latitude = attrs.get('latitude', getattr(self.instance, 'latitude', None))
        longitude = attrs.get('longitude', getattr(self.instance, 'longitude', None))
        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError({'latitude': 'Latitude and longitude must be supplied together.'})
        if self.instance is None and geography_stop is None:
            raise serializers.ValidationError(
                {'geography_stop': 'Select an existing geography master bus stop.'}
            )
        route = self.context.get('route')
        if geography_stop and not geography_stop.has_verified_geography:
            raise serializers.ValidationError(
                {'geography_stop': 'Select an active, admin-verified geography stop.'}
            )
        if route and geography_stop and RouteStop.objects.filter(
            route=route,
            geography_stop=geography_stop,
            is_active=True,
        ).exclude(pk=getattr(self.instance, 'pk', None)).exists():
            raise serializers.ValidationError(
                {'geography_stop': 'This geography stop is already on the route.'}
            )
        return attrs

    def create(self, validated_data):
        geography_stop = validated_data['geography_stop']
        validated_data.update({
            'name': geography_stop.name,
            'latitude': geography_stop.latitude,
            'longitude': geography_stop.longitude,
            'provenance': geography_stop.provenance,
            'is_verified': False,
            'verified_by': None,
            'verified_at': None,
            'gps_status': 'UNKNOWN',
            'gps_provenance': '',
            'gps_source_name': '',
            'verification_status': 'UNVERIFIED',
            'provenance_name': '',
            'verification_notes': '',
        })
        return super().create(validated_data)

    def update(self, instance, validated_data):
        geography_stop = validated_data.get('geography_stop')
        if geography_stop and geography_stop.pk != instance.geography_stop_id:
            validated_data.update({
                'name': geography_stop.name,
                'latitude': geography_stop.latitude,
                'longitude': geography_stop.longitude,
                'provenance': geography_stop.provenance,
                'is_verified': False,
                'verified_by': None,
                'verified_at': None,
                'gps_status': 'UNKNOWN',
                'gps_provenance': '',
                'gps_source_name': '',
                'verification_status': 'UNVERIFIED',
                'provenance': '',
                'provenance_name': '',
                'verification_notes': '',
            })
        return super().update(instance, validated_data)

    def validate_sequence(self, value):
        if value < 1:
            raise serializers.ValidationError('Stop sequence must start at 1.')
        return value


class RouteSerializer(serializers.ModelSerializer):
    operator_id = serializers.IntegerField(source='operator.id', read_only=True)
    origin_stop_name = serializers.CharField(source='origin_stop.name', read_only=True, allow_null=True)
    destination_stop_name = serializers.CharField(source='destination_stop.name', read_only=True, allow_null=True)
    stops = serializers.SerializerMethodField()
    eligibility = serializers.SerializerMethodField()

    class Meta:
        model = Route
        extra_kwargs = {
            'origin': {'required': False},
            'destination': {'required': False},
        }
        fields = (
            'id',
            'operator_id',
            'unique_identifier',
            'name',
            'origin',
            'destination',
            'origin_stop',
            'origin_stop_name',
            'destination_stop',
            'destination_stop_name',
            'distance_km',
            'estimated_duration_minutes',
            'approval_status',
            'verification_status',
            'provenance',
            'provenance_name',
            'verification_notes',
            'rejection_reason',
            'rejected_by',
            'rejected_at',
            'geometry',
            'geometry_provenance',
            'geometry_source_name',
            'geometry_verified_by',
            'geometry_verified_at',
            'verified_by',
            'verified_at',
            'is_active',
            'stops',
            'eligibility',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id', 'operator_id', 'unique_identifier', 'approval_status',
            'verification_status', 'provenance', 'geometry', 'stops',
            'origin_stop_name', 'destination_stop_name',
            'provenance_name', 'verification_notes',
            'geometry_provenance', 'geometry_source_name',
            'geometry_verified_by', 'geometry_verified_at',
            'verified_by', 'verified_at', 'eligibility', 'created_at', 'updated_at',
            'rejection_reason', 'rejected_by', 'rejected_at',
        )

    def get_eligibility(self, obj):
        return obj.eligibility()

    def get_stops(self, obj):
        return RouteStopSerializer(obj.ordered_stops, many=True).data

    def validate_name(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError('Route name must be at least 2 characters.')
        return cleaned

    def validate(self, attrs):
        attrs = super().validate(attrs)
        current_origin = getattr(self.instance, 'origin_stop', None)
        current_destination = getattr(self.instance, 'destination_stop', None)
        origin_stop = attrs.get('origin_stop', current_origin)
        destination_stop = attrs.get('destination_stop', current_destination)
        endpoint_was_provided = 'origin_stop' in attrs or 'destination_stop' in attrs

        if endpoint_was_provided and (origin_stop is None or destination_stop is None):
            raise serializers.ValidationError({
                'origin_stop': 'Select both origin_stop and destination_stop.',
                'destination_stop': 'Select both origin_stop and destination_stop.',
            })
        if origin_stop is not None and destination_stop is not None:
            if origin_stop.pk == destination_stop.pk:
                raise serializers.ValidationError(
                    {'destination_stop': 'Route origin and destination must be different bus stops.'}
                )
            for field, stop in (
                ('origin_stop', origin_stop),
                ('destination_stop', destination_stop),
            ):
                if not stop.has_verified_geography:
                    raise serializers.ValidationError({
                        field: 'Choose an active, administrator-verified geography bus stop.'
                    })
            attrs['origin'] = origin_stop.city.name
            attrs['destination'] = destination_stop.city.name

            if self.instance is not None:
                active_stops = list(self.instance.ordered_stops)
                intermediate_ids = {
                    item.geography_stop_id for item in active_stops[1:-1]
                    if item.geography_stop_id is not None
                }
                if origin_stop.pk in intermediate_ids or destination_stop.pk in intermediate_ids:
                    raise serializers.ValidationError(
                        'Route endpoints cannot duplicate an intermediate stop.'
                    )
        elif self.instance is None:
            missing = {}
            if not attrs.get('origin'):
                missing['origin'] = 'Provide an origin or select an origin bus stop.'
            if not attrs.get('destination'):
                missing['destination'] = 'Provide a destination or select a destination bus stop.'
            if missing:
                raise serializers.ValidationError(missing)
        return attrs

    @staticmethod
    def _endpoint_values(geography_stop):
        return {
            'geography_stop': geography_stop,
            'name': geography_stop.name,
            'latitude': geography_stop.latitude,
            'longitude': geography_stop.longitude,
            'gps_status': 'UNKNOWN',
            'gps_provenance': '',
            'gps_source_name': '',
            'is_verified': False,
            'verified_by': None,
            'verified_at': None,
            'verification_status': 'UNVERIFIED',
            'provenance': '',
            'provenance_name': '',
            'verification_notes': '',
        }

    def create(self, validated_data):
        from django.db import transaction

        with transaction.atomic():
            route = super().create(validated_data)
            if route.origin_stop_id and route.destination_stop_id:
                RouteStop.objects.create(
                    route=route,
                    sequence=1,
                    **self._endpoint_values(route.origin_stop),
                )
                RouteStop.objects.create(
                    route=route,
                    sequence=2,
                    **self._endpoint_values(route.destination_stop),
                )
        return route

    def update(self, instance, validated_data):
        route_fields = (
            'name',
            'origin',
            'destination',
            'origin_stop',
            'destination_stop',
            'distance_km',
            'estimated_duration_minutes',
        )
        changed = any(
            field in validated_data and validated_data[field] != getattr(instance, field)
            for field in route_fields
        )
        from django.db import transaction

        with transaction.atomic():
            instance = super().update(instance, validated_data)
            if 'origin_stop' in validated_data or 'destination_stop' in validated_data:
                ordered = list(instance.ordered_stops)
                if not ordered:
                    RouteStop.objects.create(
                        route=instance,
                        sequence=1,
                        **self._endpoint_values(instance.origin_stop),
                    )
                    RouteStop.objects.create(
                        route=instance,
                        sequence=2,
                        **self._endpoint_values(instance.destination_stop),
                    )
                else:
                    first = ordered[0]
                    last = ordered[-1] if len(ordered) > 1 else None
                    if last is not None:
                        RouteStop.objects.filter(pk__in=[first.pk, last.pk]).update(
                            geography_stop=None
                        )
                    for field, value in self._endpoint_values(instance.origin_stop).items():
                        setattr(first, field, value)
                    first.save()
                    if last is not None:
                        for field, value in self._endpoint_values(instance.destination_stop).items():
                            setattr(last, field, value)
                        last.save()
                    else:
                        RouteStop.objects.create(
                            route=instance,
                            sequence=2,
                            **self._endpoint_values(instance.destination_stop),
                        )
        if changed:
            instance.approval_status = Route.ApprovalStatus.DRAFT
            instance.verification_status = 'UNVERIFIED'
            instance.verified_by = None
            instance.verified_at = None
            instance.provenance = ''
            instance.provenance_name = ''
            instance.verification_notes = ''
            instance.geometry = {}
            instance.geometry_provenance = ''
            instance.geometry_source_name = ''
            instance.geometry_verified_by = None
            instance.geometry_verified_at = None
            instance.save(update_fields=[
                'approval_status',
                'verification_status',
                'verified_by',
                'verified_at',
                'provenance',
                'provenance_name',
                'verification_notes',
                'geometry',
                'geometry_provenance',
                'geometry_source_name',
                'geometry_verified_by',
                'geometry_verified_at',
                'updated_at',
            ])
        return instance


class TripScheduleSerializer(serializers.ModelSerializer):
    route_name = serializers.CharField(source='route.name', read_only=True)
    bus_name = serializers.CharField(source='bus.name', read_only=True)
    boarding_stop_name = serializers.CharField(source='boarding_stop.name', read_only=True, allow_null=True)
    destination_stop_name = serializers.CharField(source='destination_stop.name', read_only=True, allow_null=True)

    class Meta:
        model = TripSchedule
        fields = (
            'id',
            'operator',
            'route',
            'bus',
            'route_name',
            'bus_name',
            'boarding_stop',
            'boarding_stop_name',
            'destination_stop',
            'destination_stop_name',
            'departure_at',
            'arrival_at',
            'fare',
            'status',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id', 'operator', 'route_name', 'bus_name',
            'boarding_stop_name', 'destination_stop_name',
            'created_at', 'updated_at',
        )

    def validate(self, attrs):
        departure = attrs.get('departure_at', getattr(self.instance, 'departure_at', None))
        arrival = attrs.get('arrival_at', getattr(self.instance, 'arrival_at', None))
        route = attrs.get('route', getattr(self.instance, 'route', None))
        bus = attrs.get('bus', getattr(self.instance, 'bus', None))
        boarding_stop = attrs.get('boarding_stop', getattr(self.instance, 'boarding_stop', None))
        destination_stop = attrs.get(
            'destination_stop',
            getattr(self.instance, 'destination_stop', None),
        )
        status = attrs.get(
            'status',
            getattr(self.instance, 'status', TripSchedule.Status.SCHEDULED),
        )
        now = timezone.now()
        if not departure or not arrival:
            raise serializers.ValidationError({'departure_at': 'Departure and arrival times are required.'})
        if arrival <= departure:
            raise serializers.ValidationError({'arrival_at': 'Arrival must be later than departure.'})
        departure_changed = self.instance is None or (
            'departure_at' in attrs and departure != self.instance.departure_at
        )
        if departure_changed and departure <= now:
            raise serializers.ValidationError({'departure_at': 'Departure must be in the future.'})
        if self.instance is None:
            if status != TripSchedule.Status.SCHEDULED:
                raise serializers.ValidationError({
                    'status': 'New journeys must start in Scheduled status.'
                })
        elif status != self.instance.status:
            allowed_transitions = {
                TripSchedule.Status.SCHEDULED: {
                    TripSchedule.Status.IN_PROGRESS,
                    TripSchedule.Status.CANCELLED,
                },
                TripSchedule.Status.IN_PROGRESS: {
                    TripSchedule.Status.COMPLETED,
                    TripSchedule.Status.CANCELLED,
                },
                TripSchedule.Status.COMPLETED: set(),
                TripSchedule.Status.CANCELLED: set(),
            }
            if status not in allowed_transitions[self.instance.status]:
                raise serializers.ValidationError({
                    'status': 'This journey status transition is not allowed.'
                })
            if status == TripSchedule.Status.IN_PROGRESS and not (
                departure <= now < arrival
            ):
                raise serializers.ValidationError({
                    'status': 'A journey can start only between its scheduled departure and arrival.'
                })
            if status == TripSchedule.Status.COMPLETED and now < arrival:
                raise serializers.ValidationError({
                    'status': 'A journey can be completed only after its scheduled arrival.'
                })
        if route and bus and route.operator_id != bus.operator_id:
            raise serializers.ValidationError({'bus': 'Bus must belong to the route operator.'})
        if route and not route.is_active:
            raise serializers.ValidationError({'route': 'Inactive routes cannot be scheduled.'})
        if route:
            if route.approval_status != Route.ApprovalStatus.APPROVED:
                raise serializers.ValidationError({'route': 'Only approved routes can be scheduled.'})
            eligibility = route.eligibility()
            if not eligibility['eligible']:
                raise serializers.ValidationError({
                    'route': 'Route must be eligible and contain at least 15 verified ordered stops.'
                })
        if bus and (not bus.is_active or bus.status != bus.Status.ACTIVE):
            raise serializers.ValidationError({'bus': 'Only active buses can be scheduled.'})
        if route and (boarding_stop is None or destination_stop is None):
            raise serializers.ValidationError({
                'boarding_stop': 'Select a boarding stop.',
                'destination_stop': 'Select a destination stop.',
            })
        if boarding_stop and destination_stop:
            if boarding_stop.route_id != route.id:
                raise serializers.ValidationError({'boarding_stop': 'Boarding stop must belong to the selected route.'})
            if destination_stop.route_id != route.id:
                raise serializers.ValidationError({'destination_stop': 'Destination stop must belong to the selected route.'})
            if not boarding_stop.is_active:
                raise serializers.ValidationError({'boarding_stop': 'Boarding stop must be active.'})
            if not destination_stop.is_active:
                raise serializers.ValidationError({'destination_stop': 'Destination stop must be active.'})
            if destination_stop.sequence <= boarding_stop.sequence:
                raise serializers.ValidationError({
                    'destination_stop': 'Destination stop must occur after the boarding stop in route order.'
                })
        operator = self.context.get('operator')
        operator_id = (
            operator.id
            if operator is not None
            else getattr(self.instance, 'operator_id', None)
        )
        if route and operator_id:
            if route.operator_id != operator_id:
                raise serializers.ValidationError({'route': 'Route must belong to your operator account.'})
            if bus and bus.operator_id != operator_id:
                raise serializers.ValidationError({'bus': 'Bus must belong to your operator account.'})
        if bus and departure and arrival and status != TripSchedule.Status.CANCELLED:
            overlaps = TripSchedule.objects.filter(
                bus=bus,
                departure_at__lt=arrival,
                arrival_at__gt=departure,
            ).exclude(status=TripSchedule.Status.CANCELLED)
            if self.instance:
                overlaps = overlaps.exclude(pk=self.instance.pk)
            if overlaps.exists():
                raise serializers.ValidationError({
                    'departure_at': 'This bus already has a journey scheduled during the selected time.'
                })
        return attrs
