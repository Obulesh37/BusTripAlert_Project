from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest import skipUnless

from django.core.cache import cache
from django.db import close_old_connections, connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.buses.models import Bus
from apps.operators.models import OperatorProfile
from apps.routes.models import Route, RouteStop, TripSchedule
from apps.geography.models import BusStop, City, Country, District, State


class RouteAndScheduleAPITests(TestCase):
    def setUp(self):
        cache.clear()
        self.client_api = APIClient()
        self.operator = User.objects.create_user(
            email='routes@example.com',
            password='RoutePass!2026',
            name='Route Operator',
            role=User.Role.OPERATOR,
        )
        self.profile = OperatorProfile.objects.create(
            user=self.operator,
            company_name='Route Express',
            license_number='ROUTE-001',
            approval_status=OperatorProfile.ApprovalStatus.APPROVED,
        )
        self.bus = Bus.objects.create(
            operator=self.profile,
            registration_number='TS-R-1001',
            name='Route Bus',
            total_seats=40,
        )
        self.route = Route.objects.create(
            operator=self.profile,
            name='Hyderabad to Vijayawada',
            origin='Hyderabad',
            destination='Vijayawada',
            distance_km='272.00',
            estimated_duration_minutes=360,
        )

    def test_operator_cannot_add_freeform_stops_or_schedule_unapproved_route(self):
        self.client_api.force_authenticate(user=self.operator)
        stop = self.client_api.post(f'/api/v1/routes/{self.route.id}/stops/', {
            'name': 'NTR Stadium',
            'sequence': 1,
            'is_boarding_point': True,
        }, format='json')
        self.assertEqual(stop.status_code, 400)

        departure = timezone.now() + timedelta(days=1)
        schedule = self.client_api.post('/api/v1/routes/schedules/', {
            'route': self.route.id,
            'bus': self.bus.id,
            'departure_at': departure.isoformat(),
            'arrival_at': (departure + timedelta(hours=6)).isoformat(),
            'fare': '850.00',
        }, format='json')
        self.assertEqual(schedule.status_code, 400)

    def test_operator_getting_stops_for_unowned_operatorless_route_returns_not_found(self):
        admin_route = Route.objects.create(
            name='Admin Route',
            origin='A',
            destination='B',
        )
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.get(f'/api/v1/routes/{admin_route.id}/stops/')
        self.assertEqual(response.status_code, 404)

    def test_schedule_rejects_route_and_bus_from_different_operator(self):
        other = User.objects.create_user(
            email='otherroute@example.com',
            password='RoutePass!2026',
            name='Other Route',
            role=User.Role.OPERATOR,
        )
        other_profile = OperatorProfile.objects.create(
            user=other,
            company_name='Other Route',
            license_number='ROUTE-002',
            approval_status=OperatorProfile.ApprovalStatus.APPROVED,
        )
        other_route = Route.objects.create(
            operator=other_profile,
            name='Other',
            origin='A',
            destination='B',
            distance_km='10',
            estimated_duration_minutes=30,
        )
        departure = timezone.now() + timedelta(days=2)
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/routes/schedules/', {
            'route': other_route.id,
            'bus': self.bus.id,
            'departure_at': departure.isoformat(),
            'arrival_at': (departure + timedelta(hours=1)).isoformat(),
            'fare': '100',
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_schedule_rejects_inactive_bus(self):
        self.bus.status = Bus.Status.UNAVAILABLE
        self.bus.is_active = False
        self.bus.save(update_fields=['status', 'is_active'])
        departure = timezone.now() + timedelta(days=2)
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/routes/schedules/', {
            'route': self.route.id,
            'bus': self.bus.id,
            'departure_at': departure.isoformat(),
            'arrival_at': (departure + timedelta(hours=1)).isoformat(),
            'fare': '100',
        }, format='json')
        self.assertEqual(response.status_code, 400)


class JourneyManagementAPITests(TestCase):
    def setUp(self):
        self.client_api = APIClient()
        self.admin = User.objects.create_user(
            email='journey-admin@example.com',
            password='AdminPass!2026',
            role=User.Role.ADMIN,
        )
        self.operator = User.objects.create_user(
            email='journey@example.com',
            password='JourneyPass!2026',
            role=User.Role.OPERATOR,
        )
        self.profile = OperatorProfile.objects.create(
            user=self.operator,
            company_name='Journey Express',
            license_number='JOURNEY-001',
            approval_status=OperatorProfile.ApprovalStatus.APPROVED,
        )
        self.bus = Bus.objects.create(
            operator=self.profile,
            registration_number='TS-J-1001',
            name='Journey Bus',
            total_seats=40,
            status=Bus.Status.ACTIVE,
            is_active=True,
        )
        self.other = User.objects.create_user(
            email='journey-other@example.com',
            password='JourneyPass!2026',
            role=User.Role.OPERATOR,
        )
        self.other_profile = OperatorProfile.objects.create(
            user=self.other,
            company_name='Other Journey',
            license_number='JOURNEY-002',
            approval_status=OperatorProfile.ApprovalStatus.APPROVED,
        )
        self.other_bus = Bus.objects.create(
            operator=self.other_profile,
            registration_number='TS-J-1002',
            name='Other Bus',
            total_seats=40,
        )
        country = Country.objects.create(
            name='India',
            code='IN',
            is_verified=True,
            verified_by=self.admin,
            provenance='https://example.test/country',
            provenance_name='Test country source',
            verification_notes='Verified.',
        )
        state = State.objects.create(
            country=country,
            name='Telangana',
            code='TG',
            is_verified=True,
            verified_by=self.admin,
            provenance='https://example.test/state',
            provenance_name='Test state source',
            verification_notes='Verified.',
        )
        district = District.objects.create(
            state=state,
            name='Hyderabad',
            is_verified=True,
            verified_by=self.admin,
            provenance='https://example.test/district',
            provenance_name='Test district source',
            verification_notes='Verified.',
        )
        self.route = Route.objects.create(
            operator=self.profile,
            name='Journey Test Route',
            origin='Vijayawada',
            destination='Hyderabad',
            distance_km='272',
            estimated_duration_minutes=360,
            approval_status=Route.ApprovalStatus.APPROVED,
            verification_status='VERIFIED',
            verified_by=self.admin,
            provenance='https://example.test/route',
            provenance_name='Test route source',
            verification_notes='Verified.',
        )
        for sequence in range(1, 16):
            city_name = 'Vijayawada' if sequence == 1 else 'Hyderabad' if sequence == 15 else f'Stop City {sequence}'
            city = City.objects.create(
                district=district,
                name=city_name,
                is_verified=True,
                verified_by=self.admin,
                provenance='https://example.test/city',
                provenance_name='Test city source',
                verification_notes='Verified.',
            )
            geography_stop = BusStop.objects.create(
                city=city,
                name=f'{city_name} Stop',
                is_verified=True,
                verified_by=self.admin,
                provenance='https://example.test/stop',
                provenance_name='Test stop source',
                verification_notes='Verified.',
            )
            RouteStop.objects.create(
                route=self.route,
                geography_stop=geography_stop,
                name=geography_stop.name,
                sequence=sequence,
                is_verified=True,
                verified_by=self.admin,
                verified_at=timezone.now(),
                verification_status='VERIFIED',
                provenance='https://example.test/route-stop',
                provenance_name='Test route stop source',
                verification_notes='Verified.',
                is_boarding_point=True,
            )
            if sequence == 1:
                self.route.origin_stop = geography_stop
            if sequence == 15:
                self.route.destination_stop = geography_stop
        self.route.save(update_fields=['origin_stop', 'destination_stop'])

    def payload(self, **overrides):
        departure = timezone.now() + timedelta(days=2)
        stops = list(self.route.ordered_stops)
        payload = {
            'bus': self.bus.id,
            'route': self.route.id,
            'boarding_stop': stops[0].id,
            'destination_stop': stops[-1].id,
            'departure_at': departure.isoformat(),
            'arrival_at': (departure + timedelta(hours=6)).isoformat(),
            'fare': '850.00',
            'status': 'SCHEDULED',
        }
        payload.update(overrides)
        return payload

    def test_successful_journey_creation_and_listing(self):
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/operator/journeys/', self.payload(), format='json')
        self.assertEqual(response.status_code, 201, response.data)
        listed = self.client_api.get('/api/v1/operator/journeys/')
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data['data']['schedules']), 1)

    def test_operator_to_customer_journey_workflow_with_verified_test_fixtures(self):
        self.profile.approval_status = OperatorProfile.ApprovalStatus.PENDING
        self.profile.save(update_fields=['approval_status'])

        admin_client = APIClient()
        admin_client.force_authenticate(user=self.admin)
        operator_approval = admin_client.post(
            f'/api/v1/operators/profiles/{self.profile.id}/approve/',
        )
        self.assertEqual(operator_approval.status_code, 200, operator_approval.data)

        operator_client = APIClient()
        operator_client.force_authenticate(user=self.operator)
        bus_response = operator_client.post('/api/v1/buses/', {
            'registration_number': 'TS-E2E-6001',
            'name': 'Journey Workflow Test Bus',
            'bus_type': 'AC',
            'total_seats': 40,
        }, format='json')
        self.assertEqual(bus_response.status_code, 201, bus_response.data)
        bus_id = bus_response.data['data']['bus']['id']

        self.route.approval_status = Route.ApprovalStatus.DRAFT
        self.route.verification_status = 'UNVERIFIED'
        self.route.verified_by = None
        self.route.verified_at = None
        self.route.save(update_fields=[
            'approval_status',
            'verification_status',
            'verified_by',
            'verified_at',
        ])
        route_verification = admin_client.post(
            f'/api/v1/routes/{self.route.id}/verify/',
            {
                'provenance': 'https://example.test/verified-test-route',
                'provenance_name': 'Test fixture route source',
                'verification_notes': 'Test-only evidence; not operational geography.',
            },
            format='json',
        )
        self.assertEqual(route_verification.status_code, 200, route_verification.data)

        for route_stop in self.route.ordered_stops:
            stop_verification = admin_client.post(
                f'/api/v1/routes/{self.route.id}/stops/{route_stop.id}/verify/',
                {
                    'provenance': 'https://example.test/verified-test-stop',
                    'provenance_name': 'Test fixture stop source',
                    'verification_notes': 'Test-only stop evidence.',
                },
                format='json',
            )
            self.assertEqual(stop_verification.status_code, 200, stop_verification.data)

        approval = admin_client.post(f'/api/v1/routes/{self.route.id}/approve/')
        self.assertEqual(approval.status_code, 200, approval.data)
        eligibility = operator_client.get(
            f'/api/v1/routes/{self.route.id}/eligibility/',
        )
        self.assertTrue(eligibility.data['data']['eligibility']['eligible'])

        journey = operator_client.post(
            '/api/v1/operator/journeys/',
            self.payload(bus=bus_id),
            format='json',
        )
        self.assertEqual(journey.status_code, 201, journey.data)
        journey_id = journey.data['data']['schedule']['id']

        route_stops = list(self.route.ordered_stops)
        customer_client = APIClient()
        search = customer_client.get('/api/v1/journeys/search/', {
            'source': route_stops[0].geography_stop_id,
            'destination': route_stops[-1].geography_stop_id,
            'date': timezone.localtime(
                TripSchedule.objects.get(pk=journey_id).departure_at,
            ).date().isoformat(),
        })
        self.assertEqual(search.status_code, 200, search.data)
        self.assertEqual(
            [item['id'] for item in search.data['data']['journeys']],
            [journey_id],
        )

        detail = customer_client.get(f'/api/v1/journeys/{journey_id}/')
        stops = customer_client.get(f'/api/v1/journeys/{journey_id}/stops/')
        self.assertEqual(detail.status_code, 200, detail.data)
        self.assertEqual(stops.status_code, 200, stops.data)
        self.assertEqual(
            [item['sequence'] for item in stops.data['data']['stops']],
            list(range(1, 16)),
        )

    def test_unapproved_route_rejection(self):
        self.route.approval_status = Route.ApprovalStatus.DRAFT
        self.route.save(update_fields=['approval_status'])
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/operator/journeys/', self.payload(), format='json')
        self.assertEqual(response.status_code, 400)

    def test_ineligible_inactive_route_rejection(self):
        self.route.is_active = False
        self.route.save(update_fields=['is_active'])
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/operator/journeys/', self.payload(), format='json')
        self.assertEqual(response.status_code, 400)

    def test_fewer_than_15_stops_rejection(self):
        RouteStop.objects.filter(route=self.route, sequence__gte=15).delete()
        self.route.save(update_fields=['updated_at'])
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/operator/journeys/', self.payload(), format='json')
        self.assertEqual(response.status_code, 400)

    def test_bus_owner_and_stop_route_validation(self):
        self.client_api.force_authenticate(user=self.operator)
        owner = self.client_api.post('/api/v1/operator/journeys/', self.payload(bus=self.other_bus.id), format='json')
        self.assertEqual(owner.status_code, 400)
        stops = list(self.route.ordered_stops)
        invalid = self.client_api.post('/api/v1/operator/journeys/', self.payload(
            boarding_stop=999999,
            destination_stop=stops[-1].id,
        ), format='json')
        self.assertEqual(invalid.status_code, 400)

    def test_destination_before_boarding_rejection(self):
        stops = list(self.route.ordered_stops)
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/operator/journeys/', self.payload(
            boarding_stop=stops[-1].id,
            destination_stop=stops[0].id,
        ), format='json')
        self.assertEqual(response.status_code, 400)

    def test_valid_route_section_and_editing(self):
        stops = list(self.route.ordered_stops)
        self.client_api.force_authenticate(user=self.operator)
        created = self.client_api.post('/api/v1/operator/journeys/', self.payload(
            boarding_stop=stops[2].id,
            destination_stop=stops[6].id,
        ), format='json')
        self.assertEqual(created.status_code, 201, created.data)
        journey_id = created.data['data']['schedule']['id']
        schedule = TripSchedule.objects.get(pk=journey_id)
        schedule.departure_at = timezone.now() - timedelta(minutes=5)
        schedule.arrival_at = timezone.now() + timedelta(hours=5)
        schedule.save(update_fields=['departure_at', 'arrival_at'])
        updated = self.client_api.patch(f'/api/v1/operator/journeys/{journey_id}/', {
            'status': 'IN_PROGRESS',
        }, format='json')
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data['data']['schedule']['status'], 'IN_PROGRESS')

    def test_status_update_after_departure_and_terminal_transition_rules(self):
        stops = list(self.route.ordered_stops)
        departure = timezone.now() - timedelta(minutes=30)
        schedule = TripSchedule.objects.create(
            operator=self.profile,
            route=self.route,
            bus=self.bus,
            boarding_stop=stops[2],
            destination_stop=stops[6],
            departure_at=departure,
            arrival_at=timezone.now() + timedelta(hours=5),
            fare='600.00',
        )
        self.client_api.force_authenticate(user=self.operator)
        running = self.client_api.patch(
            f'/api/v1/operator/journeys/{schedule.id}/',
            {'status': 'IN_PROGRESS'},
            format='json',
        )
        self.assertEqual(running.status_code, 200, running.data)
        early_completion = self.client_api.patch(
            f'/api/v1/operator/journeys/{schedule.id}/',
            {'status': 'COMPLETED'},
            format='json',
        )
        self.assertEqual(early_completion.status_code, 400)
        schedule.arrival_at = timezone.now() - timedelta(minutes=1)
        schedule.save(update_fields=['arrival_at'])
        completed = self.client_api.patch(
            f'/api/v1/operator/journeys/{schedule.id}/',
            {'status': 'COMPLETED'},
            format='json',
        )
        self.assertEqual(completed.status_code, 200, completed.data)
        restarted = self.client_api.patch(
            f'/api/v1/operator/journeys/{schedule.id}/',
            {'status': 'IN_PROGRESS'},
            format='json',
        )
        self.assertEqual(restarted.status_code, 400)

    def test_status_cannot_skip_running_and_departure_cannot_be_moved_to_past(self):
        self.client_api.force_authenticate(user=self.operator)
        payload = self.payload()
        payload['status'] = 'COMPLETED'
        created = self.client_api.post('/api/v1/operator/journeys/', payload, format='json')
        self.assertEqual(created.status_code, 400)

        payload['status'] = 'SCHEDULED'
        created = self.client_api.post('/api/v1/operator/journeys/', payload, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        schedule_id = created.data['data']['schedule']['id']
        moved_departure = self.client_api.patch(
            f'/api/v1/operator/journeys/{schedule_id}/',
            {'departure_at': (timezone.now() - timedelta(minutes=1)).isoformat()},
            format='json',
        )
        self.assertEqual(moved_departure.status_code, 400)

    def test_bus_schedule_overlap_is_rejected_but_cancellation_is_allowed(self):
        self.client_api.force_authenticate(user=self.operator)
        first = self.client_api.post(
            '/api/v1/operator/journeys/',
            self.payload(),
            format='json',
        )
        self.assertEqual(first.status_code, 201, first.data)
        schedule = TripSchedule.objects.get(pk=first.data['data']['schedule']['id'])
        overlapping_payload = self.payload(
            departure_at=(schedule.departure_at + timedelta(minutes=30)).isoformat(),
            arrival_at=(schedule.arrival_at + timedelta(minutes=30)).isoformat(),
        )
        overlap = self.client_api.post(
            '/api/v1/operator/journeys/',
            overlapping_payload,
            format='json',
        )
        self.assertEqual(overlap.status_code, 400)

        cancelled = self.client_api.patch(
            f'/api/v1/operator/journeys/{schedule.id}/',
            {'status': 'CANCELLED'},
            format='json',
        )
        self.assertEqual(cancelled.status_code, 200, cancelled.data)
        accepted = self.client_api.post(
            '/api/v1/operator/journeys/',
            overlapping_payload,
            format='json',
        )
        self.assertEqual(accepted.status_code, 201, accepted.data)

    def test_operator_journey_listing_is_paginated(self):
        stops = list(self.route.ordered_stops)
        departure = timezone.now() + timedelta(days=2)
        for day in range(3):
            starts_at = departure + timedelta(days=day)
            TripSchedule.objects.create(
                operator=self.profile,
                route=self.route,
                bus=self.bus,
                boarding_stop=stops[0],
                destination_stop=stops[-1],
                departure_at=starts_at,
                arrival_at=starts_at + timedelta(hours=5),
                fare='500.00',
            )
        self.client_api.force_authenticate(user=self.operator)
        page = self.client_api.get('/api/v1/operator/journeys/?page=2&page_size=1')
        self.assertEqual(page.status_code, 200)
        self.assertEqual(len(page.data['data']['schedules']), 1)
        self.assertEqual(page.data['data']['pagination']['count'], 3)
        invalid = self.client_api.get('/api/v1/operator/journeys/?page=0&page_size=1')
        self.assertEqual(invalid.status_code, 400)

    def test_operator_cannot_edit_other_operator_journey(self):
        departure = timezone.now() + timedelta(days=3)
        schedule = None
        from apps.routes.models import TripSchedule
        schedule = TripSchedule.objects.create(
            operator=self.other_profile,
            route=self.route,
            bus=self.other_bus,
            boarding_stop=list(self.route.ordered_stops)[0],
            destination_stop=list(self.route.ordered_stops)[-1],
            departure_at=departure,
            arrival_at=departure + timedelta(hours=5),
            fare='500',
        )
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.patch(f'/api/v1/operator/journeys/{schedule.id}/', {
            'status': 'CANCELLED',
        }, format='json')
        self.assertEqual(response.status_code, 403)

    def test_admin_cannot_reassign_journey_route_and_bus_without_changing_owner(self):
        self.client_api.force_authenticate(user=self.operator)
        created = self.client_api.post(
            '/api/v1/operator/journeys/',
            self.payload(),
            format='json',
        )
        self.assertEqual(created.status_code, 201, created.data)
        journey_id = created.data['data']['schedule']['id']
        self.route.operator = self.other_profile
        self.route.save(update_fields=['operator'])
        self.client_api.force_authenticate(user=self.admin)
        response = self.client_api.patch(
            f'/api/v1/operator/journeys/{journey_id}/',
            {'route': self.route.id, 'bus': self.other_bus.id},
            format='json',
        )
        self.assertEqual(response.status_code, 400)

    def test_customer_cannot_access_operator_journey_management(self):
        passenger = User.objects.create_user(
            email='journey-passenger@example.com',
            password='Strong!Passenger#909',
            role=User.Role.PASSENGER,
        )
        self.client_api.force_authenticate(user=passenger)
        response = self.client_api.get('/api/v1/operator/journeys/')
        self.assertEqual(response.status_code, 403)

    def test_invalid_scheduling(self):
        payload = self.payload()
        payload['arrival_at'] = payload['departure_at']
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/operator/journeys/', payload, format='json')
        self.assertEqual(response.status_code, 400)


@skipUnless(
    connection.vendor == 'postgresql',
    'Concurrent schedule locking requires PostgreSQL.',
)
class PostgreSQLScheduleConcurrencyTests(TransactionTestCase):
    def setUp(self):
        JourneyManagementAPITests.setUp(self)

    def test_concurrent_overlapping_journey_creates_allow_only_one_schedule(self):
        payload = JourneyManagementAPITests.payload(self)
        barrier = Barrier(2)

        def create_journey():
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(user=self.operator)
                barrier.wait(timeout=10)
                response = client.post(
                    '/api/v1/operator/journeys/',
                    payload,
                    format='json',
                )
                return response.status_code
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _index: create_journey(), range(2)))

        self.assertCountEqual(results, [201, 400])
        self.assertEqual(
            TripSchedule.objects.filter(bus=self.bus).exclude(
                status=TripSchedule.Status.CANCELLED,
            ).count(),
            1,
        )
