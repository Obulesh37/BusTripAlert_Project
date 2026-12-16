from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.operators.models import OperatorProfile
from apps.buses.models import Bus, Fleet
from apps.routes.models import Route


class BusAPITests(TestCase):
    def setUp(self):
        cache.clear()
        self.client_api = APIClient()
        self.operator = User.objects.create_user(
            email='fleet@example.com',
            password='FleetPass!2026',
            name='Fleet Operator',
            role=User.Role.OPERATOR,
        )
        self.profile = OperatorProfile.objects.create(
            user=self.operator,
            company_name='Fleet Express',
            license_number='FLEET-001',
            approval_status=OperatorProfile.ApprovalStatus.APPROVED,
        )

    def test_operator_creates_and_owns_bus(self):
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/buses/', {
            'registration_number': 'ts 01 ab 1001',
            'name': 'Express 1',
            'bus_type': 'AC',
            'total_seats': 42,
            'seat_layout': {'rows': 14},
            'amenities': ['wifi'],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        bus = Bus.objects.get(registration_number='TS 01 AB 1001')
        self.assertEqual(bus.operator, self.profile)

    def test_operator_cannot_access_another_operator_bus(self):
        other = User.objects.create_user(
            email='otherfleet@example.com',
            password='FleetPass!2026',
            name='Other Fleet',
            role=User.Role.OPERATOR,
        )
        other_profile = OperatorProfile.objects.create(
            user=other,
            company_name='Other Fleet',
            license_number='FLEET-002',
            approval_status=OperatorProfile.ApprovalStatus.APPROVED,
        )
        bus = Bus.objects.create(
            operator=other_profile,
            registration_number='TS-OTHER-1',
            name='Other Bus',
            total_seats=30,
        )
        self.client_api.force_authenticate(user=self.operator)
        self.assertEqual(self.client_api.get(f'/api/v1/buses/{bus.id}/').status_code, 403)

    def test_duplicate_registration_number_is_rejected(self):
        Bus.objects.create(
            operator=self.profile,
            registration_number='TS 01 AB 1001',
            name='First Bus',
            total_seats=30,
        )
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/buses/', {
            'registration_number': 'ts 01 ab 1001',
            'name': 'Duplicate Bus',
            'bus_type': 'AC',
            'total_seats': 40,
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_bus_status_capacity_and_soft_deactivation(self):
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/buses/', {
            'registration_number': 'TS 01 AB 2000',
            'name': 'Capacity Bus',
            'bus_type': 'AC',
            'total_seats': 0,
        }, format='json')
        self.assertEqual(response.status_code, 400)

        bus = Bus.objects.create(
            operator=self.profile,
            registration_number='TS 01 AB 2001',
            name='Retire Bus',
            total_seats=30,
        )
        response = self.client_api.delete(f'/api/v1/buses/{bus.id}/')
        self.assertEqual(response.status_code, 200)
        bus.refresh_from_db()
        self.assertEqual(bus.status, Bus.Status.RETIRED)
        self.assertFalse(bus.is_active)

    def test_invalid_route_assignment_is_rejected(self):
        route = Route.objects.create(
            operator=self.profile,
            name='Draft Route',
            origin='A',
            destination='B',
            approval_status=Route.ApprovalStatus.DRAFT,
        )
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/buses/', {
            'registration_number': 'TS 01 AB 3001',
            'name': 'Route Bus',
            'bus_type': 'AC',
            'total_seats': 40,
            'route': route.id,
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_fleet_creation_assignment_and_cross_operator_isolation(self):
        bus = Bus.objects.create(
            operator=self.profile,
            registration_number='TS 01 AB 4001',
            name='Fleet Bus',
            total_seats=35,
        )
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post('/api/v1/buses/fleets/', {
            'name': 'Primary Fleet',
            'status': 'ACTIVE',
            'description': 'Main operator fleet',
        }, format='json')
        self.assertEqual(response.status_code, 201)
        fleet = Fleet.objects.get(name='Primary Fleet')

        response = self.client_api.post(
            f'/api/v1/buses/fleets/{fleet.id}/buses/',
            {'bus_id': bus.id},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(fleet.buses.filter(pk=bus.pk).exists())

        other = User.objects.create_user(
            email='fleet-owner@example.com',
            password='FleetPass!2026',
            role=User.Role.OPERATOR,
        )
        other_profile = OperatorProfile.objects.create(
            user=other,
            company_name='Fleet Owner',
            license_number='FLEET-OWNER-1',
            approval_status=OperatorProfile.ApprovalStatus.APPROVED,
        )
        other_bus = Bus.objects.create(
            operator=other_profile,
            registration_number='TS 01 AB 4999',
            name='Other Bus',
            total_seats=25,
        )
        response = self.client_api.post(
            f'/api/v1/buses/fleets/{fleet.id}/buses/',
            {'bus_id': other_bus.id},
            format='json',
        )
        self.assertEqual(response.status_code, 404)

    def test_inactive_bus_cannot_be_assigned_to_fleet(self):
        bus = Bus.objects.create(
            operator=self.profile,
            registration_number='TS 01 AB 5001',
            name='Inactive Fleet Bus',
            total_seats=30,
            status=Bus.Status.UNAVAILABLE,
            is_active=False,
        )
        fleet = Fleet.objects.create(
            operator=self.profile,
            name='Restricted Fleet',
        )
        self.client_api.force_authenticate(user=self.operator)
        response = self.client_api.post(
            f'/api/v1/buses/fleets/{fleet.id}/buses/',
            {'bus_id': bus.id},
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(fleet.buses.filter(pk=bus.pk).exists())

    def test_pending_operator_cannot_modify_bus_or_fleet(self):
        pending_user = User.objects.create_user(
            email='pending.fleet@example.com',
            password='FleetPass!2026',
            role=User.Role.OPERATOR,
        )
        pending_profile = OperatorProfile.objects.create(
            user=pending_user,
            company_name='Pending Fleet Operator',
            license_number='FLEET-PENDING-1',
            approval_status=OperatorProfile.ApprovalStatus.PENDING,
        )
        bus = Bus.objects.create(
            operator=pending_profile,
            registration_number='TS-PENDING-1',
            name='Pending Bus',
            total_seats=30,
        )
        fleet = Fleet.objects.create(
            operator=pending_profile,
            name='Pending Fleet',
        )
        self.client_api.force_authenticate(user=pending_user)

        bus_update = self.client_api.patch(
            f'/api/v1/buses/{bus.id}/',
            {'name': 'Changed Bus'},
            format='json',
        )
        bus_delete = self.client_api.delete(f'/api/v1/buses/{bus.id}/')
        fleet_update = self.client_api.patch(
            f'/api/v1/buses/fleets/{fleet.id}/',
            {'name': 'Changed Fleet'},
            format='json',
        )
        fleet_delete = self.client_api.delete(f'/api/v1/buses/fleets/{fleet.id}/')

        self.assertEqual(bus_update.status_code, 403)
        self.assertEqual(bus_delete.status_code, 403)
        self.assertEqual(fleet_update.status_code, 403)
        self.assertEqual(fleet_delete.status_code, 403)
        bus.refresh_from_db()
        fleet.refresh_from_db()
        self.assertEqual(bus.name, 'Pending Bus')
        self.assertTrue(bus.is_active)
        self.assertEqual(fleet.name, 'Pending Fleet')
        self.assertTrue(fleet.is_active)

        admin = User.objects.create_user(
            email='fleet.admin@example.com',
            password='FleetPass!2026',
            role=User.Role.ADMIN,
        )
        self.client_api.force_authenticate(user=admin)
        self.assertEqual(
            self.client_api.patch(
                f'/api/v1/buses/{bus.id}/',
                {'name': 'Admin Updated Bus'},
                format='json',
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client_api.patch(
                f'/api/v1/buses/fleets/{fleet.id}/',
                {'name': 'Admin Updated Fleet'},
                format='json',
            ).status_code,
            200,
        )
