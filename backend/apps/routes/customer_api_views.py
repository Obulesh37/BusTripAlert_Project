from datetime import datetime

from django.db.models import F, Q
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.accounts.api_views import api_error, api_success
from apps.geography.models import BusStop
from apps.operators.models import OperatorProfile
from apps.routes.models import Route, RouteStop, TripSchedule


def _positive_id(request, field):
    value = (request.query_params.get(field) or '').strip()
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _public_schedule_queryset():
    now = timezone.now()
    return (
        TripSchedule.objects.select_related(
            'operator',
            'operator__user',
            'bus',
            'route',
            'route__operator',
            'route__operator__user',
            'boarding_stop',
            'destination_stop',
            'boarding_stop__geography_stop',
            'destination_stop__geography_stop',
        )
        .filter(
            route__is_active=True,
            route__approval_status=Route.ApprovalStatus.APPROVED,
            operator__approval_status=OperatorProfile.ApprovalStatus.APPROVED,
            operator__user__is_active=True,
            bus__is_active=True,
            bus__status='ACTIVE',
            status__in=(TripSchedule.Status.SCHEDULED, TripSchedule.Status.IN_PROGRESS),
            boarding_stop__isnull=False,
            destination_stop__isnull=False,
        )
        .filter(
            Q(
                status=TripSchedule.Status.IN_PROGRESS,
                departure_at__lte=now,
                arrival_at__gt=now,
            )
            | Q(status=TripSchedule.Status.SCHEDULED, departure_at__gt=now)
        )
        .filter(
            boarding_stop__route_id=F('route_id'),
            destination_stop__route_id=F('route_id'),
        )
        .filter(operator_id=F('route__operator_id'))
        .filter(operator_id=F('bus__operator_id'))
    )


def _route_eligibility(route_ids):
    eligible = set()
    for route in Route.objects.filter(pk__in=route_ids).iterator():
        if route.eligibility()['eligible']:
            eligible.add(route.pk)
    return eligible


def _valid_public_schedule(schedule):
    return bool(
        schedule.route.is_active
        and schedule.route.approval_status == Route.ApprovalStatus.APPROVED
        and schedule.route.has_active_approved_operator
        and schedule.operator_id == schedule.route.operator_id
        and schedule.operator_id == schedule.bus.operator_id
        and schedule.operator.is_approved
        and schedule.operator.user.is_active
        and schedule.route.eligibility()['eligible']
        and schedule.bus.is_active
        and schedule.bus.status == schedule.bus.Status.ACTIVE
        and schedule.status in (
            TripSchedule.Status.SCHEDULED,
            TripSchedule.Status.IN_PROGRESS,
        )
        and (
            (
                schedule.status == TripSchedule.Status.IN_PROGRESS
                and schedule.departure_at <= timezone.now() < schedule.arrival_at
            )
            or schedule.departure_at > timezone.now()
        )
        and schedule.boarding_stop_id
        and schedule.destination_stop_id
        and schedule.boarding_stop.route_id == schedule.route_id
        and schedule.destination_stop.route_id == schedule.route_id
        and schedule.destination_stop.sequence > schedule.boarding_stop.sequence
    )


def _journey_data(schedule):
    return {
        'id': schedule.pk,
        'bus': {
            'id': schedule.bus_id,
            'name': schedule.bus.name,
            'registration_number': schedule.bus.registration_number,
        },
        'route': {
            'id': schedule.route_id,
            'name': schedule.route.name,
            'origin': schedule.route.origin,
            'destination': schedule.route.destination,
        },
        'boarding_stop': {
            'id': schedule.boarding_stop_id,
            'geography_stop': schedule.boarding_stop.geography_stop_id,
            'name': schedule.boarding_stop.name,
            'sequence': schedule.boarding_stop.sequence,
        },
        'destination_stop': {
            'id': schedule.destination_stop_id,
            'geography_stop': schedule.destination_stop.geography_stop_id,
            'name': schedule.destination_stop.name,
            'sequence': schedule.destination_stop.sequence,
        },
        'departure_at': schedule.departure_at,
        'arrival_at': schedule.arrival_at,
        'status': schedule.status,
    }


class CustomerJourneySearchAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        source_id = _positive_id(request, 'source')
        destination_id = _positive_id(request, 'destination')
        if source_id is None:
            return api_error('Invalid source stop.', {'source': ['Provide a positive bus stop id.']}, 400)
        if destination_id is None:
            return api_error(
                'Invalid destination stop.',
                {'destination': ['Provide a positive bus stop id.']},
                400,
            )
        if source_id == destination_id:
            return api_error(
                'Source and destination must be different.',
                {'destination': ['Choose a stop different from the source.']},
                400,
            )

        source = BusStop.objects.select_related(
            'city__district__state__country',
            'locality',
        ).filter(pk=source_id, is_active=True).first()
        if source is None or not source.has_verified_geography:
            return api_error('Invalid source stop.', {'source': ['Select a verified bus stop.']}, 400)
        destination = BusStop.objects.select_related(
            'city__district__state__country',
            'locality',
        ).filter(pk=destination_id, is_active=True).first()
        if destination is None or not destination.has_verified_geography:
            return api_error(
                'Invalid destination stop.',
                {'destination': ['Select a verified bus stop.']},
                400,
            )

        date_value = (request.query_params.get('date') or '').strip()
        try:
            journey_date = datetime.strptime(date_value, '%Y-%m-%d').date()
        except ValueError:
            return api_error(
                'Invalid journey date.',
                {'date': ['Provide a date in YYYY-MM-DD format.']},
                400,
            )

        departure_value = (request.query_params.get('departure_time') or '').strip()
        departure_time = None
        if departure_value:
            try:
                departure_time = datetime.strptime(departure_value, '%H:%M').time()
            except ValueError:
                return api_error(
                    'Invalid departure time.',
                    {'departure_time': ['Provide a time in HH:MM 24-hour format.']},
                    400,
                )

        filter_type = (request.query_params.get('filter') or 'all').strip().lower()
        if filter_type not in ('all', 'running', 'upcoming'):
            return api_error(
                'Invalid journey filter.',
                {'filter': ['Choose all, running, or upcoming.']},
                400,
            )

        bus_query = (request.query_params.get('bus') or '').strip()
        if len(bus_query) > 100:
            return api_error(
                'Bus search term is too long.',
                {'bus': ['Use 100 characters or fewer.']},
                400,
            )

        route_positions = {}
        stop_rows = RouteStop.objects.filter(
            route__is_active=True,
            route__approval_status=Route.ApprovalStatus.APPROVED,
            route__operator__approval_status=OperatorProfile.ApprovalStatus.APPROVED,
            route__operator__user__is_active=True,
            is_active=True,
            geography_stop_id__in=(source_id, destination_id),
        ).values_list('route_id', 'geography_stop_id', 'sequence')
        for route_id, geography_stop_id, sequence in stop_rows:
            route_positions.setdefault(route_id, {})[geography_stop_id] = sequence

        matching_routes = {
            route_id
            for route_id, positions in route_positions.items()
            if source_id in positions
            and destination_id in positions
            and positions[source_id] < positions[destination_id]
        }
        if not matching_routes:
            return self._empty_or_error(request, filter_type)

        schedules = _public_schedule_queryset().filter(route_id__in=matching_routes)
        section_conditions = Q()
        for route_id in matching_routes:
            positions = route_positions[route_id]
            section_conditions |= Q(
                route_id=route_id,
                boarding_stop__sequence__lte=positions[source_id],
                destination_stop__sequence__gte=positions[destination_id],
            )
        schedules = schedules.filter(section_conditions)
        schedules = schedules.filter(departure_at__date=journey_date)
        if departure_time is not None:
            schedules = schedules.filter(departure_at__time__gte=departure_time)
        if filter_type == 'running':
            schedules = schedules.filter(status=TripSchedule.Status.IN_PROGRESS)
        elif filter_type == 'upcoming':
            schedules = schedules.filter(
                status=TripSchedule.Status.SCHEDULED,
                departure_at__gt=timezone.now(),
            )
        if bus_query:
            schedules = schedules.filter(
                Q(bus__name__icontains=bus_query)
                | Q(bus__registration_number__icontains=bus_query)
            )

        eligible_route_ids = _route_eligibility(
            schedules.values_list('route_id', flat=True).distinct()
        )
        schedules = schedules.filter(route_id__in=eligible_route_ids).distinct()
        try:
            page = int(request.query_params.get('page', 1))
            page_size = int(request.query_params.get('page_size', 20))
        except (TypeError, ValueError):
            return api_error(
                'Invalid pagination parameters.',
                {'page': ['Page and page_size must be positive integers.']},
                400,
            )
        if page < 1 or page_size < 1 or page_size > 100:
            return api_error(
                'Invalid pagination parameters.',
                {'page': ['Use page >= 1 and page_size between 1 and 100.']},
                400,
            )
        count = schedules.count()
        start = (page - 1) * page_size
        results = schedules.order_by('departure_at', 'id')[start:start + page_size]
        return api_success('Journeys retrieved successfully.', {
            'journeys': [_journey_data(item) for item in results],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'count': count,
                'total_pages': (count + page_size - 1) // page_size,
            },
            'filter': filter_type,
            'live_tracking_available': False,
        })

    @staticmethod
    def _empty_or_error(request, filter_type):
        try:
            page = int(request.query_params.get('page', 1))
            page_size = int(request.query_params.get('page_size', 20))
        except (TypeError, ValueError):
            return api_error(
                'Invalid pagination parameters.',
                {'page': ['Page and page_size must be positive integers.']},
                400,
            )
        if page < 1 or page_size < 1 or page_size > 100:
            return api_error(
                'Invalid pagination parameters.',
                {'page': ['Use page >= 1 and page_size between 1 and 100.']},
                400,
            )
        return api_success('No journeys cover the selected route section.', {
            'journeys': [],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'count': 0,
                'total_pages': 0,
            },
            'filter': filter_type,
            'live_tracking_available': False,
        })


class CustomerJourneyDetailAPIView(APIView):
    permission_classes = [AllowAny]

    def get_schedule(self, pk):
        schedule = _public_schedule_queryset().filter(pk=pk).first()
        if schedule is None or not _valid_public_schedule(schedule):
            return None
        return schedule

    def get(self, request, pk):
        schedule = self.get_schedule(pk)
        if schedule is None:
            return api_error('Journey not found.', status_code=404)
        return api_success('Journey details retrieved successfully.', {
            'journey': _journey_data(schedule),
            'live_tracking_available': False,
        })


class CustomerJourneyStopsAPIView(CustomerJourneyDetailAPIView):
    def get(self, request, pk):
        schedule = self.get_schedule(pk)
        if schedule is None:
            return api_error('Journey not found.', status_code=404)
        stops = [
            {
                'id': stop.pk,
                'geography_stop': stop.geography_stop_id,
                'name': stop.name,
                'sequence': stop.sequence,
                'is_boarding_stop': stop.pk == schedule.boarding_stop_id,
                'is_destination_stop': stop.pk == schedule.destination_stop_id,
            }
            for stop in schedule.route.ordered_stops
        ]
        return api_success('Journey stops retrieved successfully.', {
            'journey_id': schedule.pk,
            'route_id': schedule.route_id,
            'stops': stops,
        })
