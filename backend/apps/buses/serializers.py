from rest_framework import serializers

from apps.buses.models import Bus, Fleet
from apps.routes.models import Route


class BusSerializer(serializers.ModelSerializer):
    operator_id = serializers.IntegerField(source='operator.id', read_only=True)
    operator_name = serializers.CharField(source='operator.company_name', read_only=True)
    route_name = serializers.CharField(source='route.name', read_only=True, allow_null=True)

    class Meta:
        model = Bus
        fields = (
            'id',
            'operator_id',
            'operator_name',
            'registration_number',
            'name',
            'bus_type',
            'total_seats',
            'seat_layout',
            'status',
            'route',
            'route_name',
            'amenities',
            'is_active',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'operator_id',
            'operator_name',
            'route_name',
            'created_at',
            'updated_at',
        )

    def validate_registration_number(self, value):
        cleaned = value.strip().upper()
        qs = Bus.objects.filter(registration_number__iexact=cleaned)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('A bus with this registration number already exists.')
        return cleaned

    def validate_seat_layout(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError('Seat layout must be a JSON object.')
        return value

    def validate_amenities(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('Amenities must be a JSON list.')
        return value

    def validate_route(self, route):
        if route is None:
            return None
        if not route.is_active:
            raise serializers.ValidationError('Inactive routes cannot be assigned to buses.')
        if route.approval_status != Route.ApprovalStatus.APPROVED:
            raise serializers.ValidationError('Only approved routes can be assigned to buses.')
        if not route.eligibility()['eligible']:
            raise serializers.ValidationError(
                'Only active, approved routes that satisfy route eligibility can be assigned.'
            )
        operator = self.context.get('operator')
        if operator and route.operator_id != operator.id:
            raise serializers.ValidationError('Route must belong to the bus operator.')
        if self.instance and route.operator_id != self.instance.operator_id:
            raise serializers.ValidationError('Route must belong to the bus operator.')
        return route

    def validate(self, attrs):
        attrs = super().validate(attrs)
        status = attrs.get('status', getattr(self.instance, 'status', Bus.Status.ACTIVE))
        if status in (
            Bus.Status.INACTIVE,
            Bus.Status.MAINTENANCE,
            Bus.Status.UNAVAILABLE,
            Bus.Status.RETIRED,
        ):
            attrs['is_active'] = False
        elif status == Bus.Status.ACTIVE:
            attrs['is_active'] = True
        total_seats = attrs.get('total_seats', getattr(self.instance, 'total_seats', 0))
        if total_seats < 1:
            raise serializers.ValidationError({'total_seats': 'Bus capacity must be at least 1.'})
        return attrs


class FleetSerializer(serializers.ModelSerializer):
    operator_id = serializers.IntegerField(source='operator.id', read_only=True)
    operator_name = serializers.CharField(source='operator.company_name', read_only=True)
    bus_ids = serializers.PrimaryKeyRelatedField(
        source='buses',
        many=True,
        queryset=Bus.objects.all(),
        required=False,
        write_only=True,
    )
    buses = serializers.SerializerMethodField()

    class Meta:
        model = Fleet
        fields = (
            'id',
            'operator_id',
            'operator_name',
            'name',
            'status',
            'description',
            'buses',
            'bus_ids',
            'is_active',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'operator_id',
            'operator_name',
            'buses',
            'created_at',
            'updated_at',
        )

    def get_buses(self, obj):
        return BusSerializer(obj.buses.all(), many=True).data

    def validate_name(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError('Fleet name must be at least 2 characters.')
        return cleaned

    def validate(self, attrs):
        attrs = super().validate(attrs)
        operator = self.context.get('operator')
        buses = attrs.get('buses')
        if operator is not None and buses is not None:
            for bus in buses:
                if bus.operator_id != operator.id:
                    raise serializers.ValidationError(
                        {'bus_ids': 'A fleet can only contain buses owned by its operator.'}
                    )
        status = attrs.get('status', getattr(self.instance, 'status', Fleet.Status.ACTIVE))
        attrs['is_active'] = status != Fleet.Status.INACTIVE
        return attrs
