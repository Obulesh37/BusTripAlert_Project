from datetime import datetime, time, timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.buses.models import Bus
from apps.geography.models import BusStop, City, District, State
from apps.operators.models import OperatorProfile
from apps.routes.models import Route, RouteStop, TripSchedule


class CustomerJourneySearchTests(TestCase):
    def setUp(self):
        self.client_api = APIClient()
        self.admin = User.objects.create_user(
            email='search-admin@example.com',
            password='SearchAdmin!2026',
            role=User.Role.ADMIN,
        )
        self.operator_user = User.objects.create_user(
            email='search-operator@example.com',
            password='SearchOperator!2026',
            role=User.Role.OPERATOR,
        )
        self.operator = OperatorProfile.objects.create(
            user=self.operator_user,
            company_name='Search Bus Lines',
            license_number='SEARCH-OP-001',
            approval_status=OperatorProfile.ApprovalStatus.APPROVED,
        )
        self.bus = Bus.objects.create(
            operator=self.operator,
            registration_number='TS-SRCH-100',
            name='Sunrise Coach',
            total_seats=40,
            status=Bus.Status.ACTIVE,
            is_active=True,
        )
        state = State.objects.create(
            name='Search State',
            code='SS',
            is_verified=True,
            verified_by=self.admin,
            provenance='https://example.test/state',
            provenance_name='Test state source',
            verification_notes='State verified.',
        )
        district = District.objects.create(
            state=state,
            name='Search District',
            is_verified=True,
            verified_by=self.admin,
            provenance='https://example.test/district',
            provenance_name='Test district source',
            verification_notes='District verified.',
        )
        self.route, self.route_stops, self.geo_stops = self.create_route(
            district,
            'Source City',
            'Destination City',
            'Search Route',
        )
        self.journey = self.create_journey()

    def create_route(self, district, origin, destination, name, operator=None):
        route = Route.objects.create(
            operator=operator or self.operator,
            name=name,
            origin=origin,
            destination=destination,
            distance_km='250',
            estimated_duration_minutes=300,
            approval_status=Route.ApprovalStatus.APPROVED,
            verification_status='VERIFIED',
            verified_by=self.admin,
            verified_at=timezone.now(),
            provenance='https://example.test/route',
            provenance_name='Test route source',
            verification_notes='Route verified.',
        )
        route_stops = []
        geography_stops = []
        for sequence in range(1, 16):
            city_name = origin if sequence == 1 else destination if sequence == 15 else f'{name} City {sequence}'
            city = City.objects.create(
                district=district,
                name=city_name,
                is_verified=True,
                verified_by=self.admin,
                provenance='https://example.test/city',
                provenance_name='Test city source',
                verification_notes='City verified.',
            )
            geo_stop = BusStop.objects.create(
                city=city,
                name=f'{city_name} Station',
                code=f'{name[:3].upper()}-{sequence}',
                is_verified=True,
                verified_by=self.admin,
                provenance='https://example.test/bus-stop',
                provenance_name='Test stop source',
                verification_notes='Stop verified.',
            )
            route_stop = RouteStop.objects.create(
                route=route,
                geography_stop=geo_stop,
                name=geo_stop.name,
                sequence=sequence,
                is_verified=True,
                verified_by=self.admin,
                verified_at=timezone.now(),
                verification_status='VERIFIED',
                provenance='https://example.test/route-stop',
                provenance_name='Test route stop source',
                verification_notes='Route stop verified.',
            )
            route_stops.append(route_stop)
            geography_stops.append(geo_stop)
        route.origin_stop = geography_stops[0]
        route.destination_stop = geography_stops[-1]
        route.save(update_fields=['origin_stop', 'destination_stop'])
        return route, route_stops, geography_stops

    def departure(self, day_offset=1, hour=10, minute=0):
        local_date = timezone.localdate() + timedelta(days=day_offset)
        return timezone.make_aware(datetime.combine(local_date, time(hour, minute)))

    def create_journey(self, *, route=None, bus=None, departure=None, status=None):
        route = route or self.route
        route_stops = list(route.ordered_stops)
        start = departure or self.departure()
        return TripSchedule.objects.create(
            operator=route.operator,
            route=route,
            bus=bus or self.bus,
            boarding_stop=route_stops[0],
            destination_stop=route_stops[-1],
            departure_at=start,
            arrival_at=start + timedelta(hours=5),
            fare='450.00',
            status=status or TripSchedule.Status.SCHEDULED,
        )

    def search(self, **params):
        defaults = {
            'source': self.geo_stops[1].id,
            'destination': self.geo_stops[5].id,
            'date': timezone.localtime(self.journey.departure_at).date().strftime('%Y-%m-%d'),
        }
        defaults.update(params)
        return self.client_api.get('/api/v1/journeys/search/', defaults)

    def test_successful_search_returns_journey_covering_requested_section(self):
        response = self.search()
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([item['id'] for item in response.data['data']['journeys']], [self.journey.id])
        self.assertEqual(
            response.data['data']['journeys'][0]['boarding_stop']['geography_stop'],
            self.geo_stops[0].id,
        )

    def test_invalid_source_and_destination_are_rejected(self):
        self.assertEqual(self.search(source='not-an-id').status_code, 400)
        self.assertEqual(self.search(destination=999999).status_code, 400)
        self.assertEqual(
            self.search(source=self.geo_stops[2].id, destination=self.geo_stops[2].id).status_code,
            400,
        )

    def test_different_routes_return_no_match(self):
        second_route, _, second_geo_stops = self.create_route(
            self.geo_stops[0].city.district,
            'Other Source',
            'Other Destination',
            'Other Route',
        )
        self.create_journey(route=second_route)
        response = self.search(
            source=self.geo_stops[1].id,
            destination=second_geo_stops[5].id,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['data']['journeys'], [])

    def test_destination_before_source_returns_no_journeys(self):
        response = self.search(source=self.geo_stops[8].id, destination=self.geo_stops[3].id)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['data']['journeys'], [])

    def test_valid_section_search_and_date_filtering(self):
        later = self.create_journey(
            departure=self.departure(day_offset=2),
        )
        response = self.search(
            source=self.geo_stops[3].id,
            destination=self.geo_stops[7].id,
            date=(timezone.localdate() + timedelta(days=2)).strftime('%Y-%m-%d'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['id'] for item in response.data['data']['journeys']], [later.id])

    def test_upcoming_filter_and_departure_time(self):
        response = self.search(filter='upcoming', departure_time='10:01')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['data']['journeys'], [])
        response = self.search(filter='upcoming', departure_time='09:59')
        self.assertEqual([item['id'] for item in response.data['data']['journeys']], [self.journey.id])

    def test_running_filter_requires_explicit_running_status(self):
        running_bus = Bus.objects.create(
            operator=self.operator,
            registration_number='TS-SRCH-101',
            name='Running Coach',
            total_seats=40,
            status=Bus.Status.ACTIVE,
            is_active=True,
        )
        running = self.create_journey(
            bus=running_bus,
            departure=timezone.now() - timedelta(hours=1),
            status=TripSchedule.Status.IN_PROGRESS,
        )
        stale_bus = Bus.objects.create(
            operator=self.operator,
            registration_number='TS-SRCH-102',
            name='Stale Status Coach',
            total_seats=40,
            status=Bus.Status.ACTIVE,
            is_active=True,
        )
        stale = self.create_journey(
            bus=stale_bus,
            departure=timezone.now() - timedelta(hours=7),
            status=TripSchedule.Status.IN_PROGRESS,
        )
        stale.arrival_at = timezone.now() - timedelta(hours=2)
        stale.save(update_fields=['arrival_at'])
        response = self.search(
            filter='running',
            date=timezone.localtime(running.departure_at).date().strftime('%Y-%m-%d'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['id'] for item in response.data['data']['journeys']], [running.id])
        self.assertNotIn(stale.id, [item['id'] for item in response.data['data']['journeys']])
        self.assertFalse(response.data['data']['live_tracking_available'])

    def test_bus_name_and_registration_search_are_case_insensitive(self):
        by_name = self.search(bus='SUNRISE')
        by_registration = self.search(bus='ts-srch-100')
        self.assertEqual(len(by_name.data['data']['journeys']), 1)
        self.assertEqual(len(by_registration.data['data']['journeys']), 1)
        self.assertEqual(self.search(bus='not found').data['data']['journeys'], [])

    def test_cancelled_and_unapproved_journeys_are_excluded(self):
        self.journey.status = TripSchedule.Status.CANCELLED
        self.journey.save(update_fields=['status'])
        self.assertEqual(self.search().data['data']['journeys'], [])
        self.journey.status = TripSchedule.Status.SCHEDULED
        self.journey.save(update_fields=['status'])
        self.bus.is_active = False
        self.bus.status = Bus.Status.INACTIVE
        self.bus.save(update_fields=['is_active', 'status'])
        self.assertEqual(self.search().data['data']['journeys'], [])
        self.bus.is_active = True
        self.bus.status = Bus.Status.ACTIVE
        self.bus.save(update_fields=['is_active', 'status'])
        self.route.approval_status = Route.ApprovalStatus.DRAFT
        self.route.save(update_fields=['approval_status'])
        self.assertEqual(self.search().data['data']['journeys'], [])

    def test_details_and_ordered_stops_are_customer_safe(self):
        detail = self.client_api.get(f'/api/v1/journeys/{self.journey.id}/')
        self.assertEqual(detail.status_code, 200)
        journey = detail.data['data']['journey']
        self.assertEqual(journey['bus']['name'], 'Sunrise Coach')
        self.assertEqual(journey['bus']['registration_number'], 'TS-SRCH-100')
        self.assertEqual(journey['route']['name'], 'Search Route')
        self.assertEqual(journey['status'], TripSchedule.Status.SCHEDULED)
        self.assertNotIn('operator', journey)
        stops = self.client_api.get(f'/api/v1/journeys/{self.journey.id}/stops/')
        self.assertEqual(stops.status_code, 200)
        returned = stops.data['data']['stops']
        self.assertEqual([item['sequence'] for item in returned], list(range(1, 16)))
        self.assertTrue(returned[0]['is_boarding_stop'])
        self.assertTrue(returned[-1]['is_destination_stop'])

    def test_customer_can_access_public_search_and_details_without_login(self):
        response = self.search()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.client_api.get(f'/api/v1/journeys/{self.journey.id}/').status_code,
            200,
        )

    def assert_public_operational_data_is_hidden(self):
        routes = self.client_api.get('/api/v1/routes/')
        self.assertEqual(routes.status_code, 200, routes.data)
        self.assertNotIn(
            self.route.id,
            [item['id'] for item in routes.data['data']['routes']],
        )
        route_search = self.client_api.get('/api/v1/routes/search/?q=Search')
        self.assertEqual(route_search.status_code, 200, route_search.data)
        self.assertNotIn(
            self.route.id,
            [item['id'] for item in route_search.data['data']['routes']],
        )
        for path in (
            f'/api/v1/routes/{self.route.id}/',
            f'/api/v1/routes/{self.route.id}/map/',
            f'/api/v1/routes/{self.route.id}/stops/',
            f'/api/v1/routes/{self.route.id}/eligibility/',
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client_api.get(path).status_code, 404)

        journeys = self.search()
        self.assertEqual(journeys.status_code, 200, journeys.data)
        self.assertEqual(journeys.data['data']['journeys'], [])
        self.assertEqual(
            self.client_api.get(f'/api/v1/journeys/{self.journey.id}/').status_code,
            404,
        )
        self.assertEqual(
            self.client_api.get(f'/api/v1/journeys/{self.journey.id}/stops/').status_code,
            404,
        )

    def test_suspended_operator_routes_and_journeys_are_not_public(self):
        self.operator.approval_status = OperatorProfile.ApprovalStatus.SUSPENDED
        self.operator.save(update_fields=['approval_status'])

        self.assert_public_operational_data_is_hidden()

    def test_deactivated_operator_routes_and_journeys_are_not_public(self):
        self.operator_user.is_active = False
        self.operator_user.save(update_fields=['is_active'])

        self.assert_public_operational_data_is_hidden()

    def test_invalid_date_time_filter_and_pagination(self):
        self.assertEqual(self.search(date='20-12-2026').status_code, 400)
        self.assertEqual(self.search(departure_time='25:00').status_code, 400)
        self.assertEqual(self.search(page_size=101).status_code, 400)
        for index, hour in enumerate((12, 14), start=1):
            bus = Bus.objects.create(
                operator=self.operator,
                registration_number=f'TS-PAGE-{index}',
                name=f'Pagination Coach {index}',
                total_seats=30,
            )
            self.create_journey(bus=bus, departure=self.departure(hour=hour))
        page = self.search(page=2, page_size=1)
        self.assertEqual(page.status_code, 200)
        self.assertEqual(len(page.data['data']['journeys']), 1)
        self.assertEqual(page.data['data']['pagination']['count'], 3)
