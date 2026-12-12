from django.test import TestCase

# Create your tests here.
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from datetime import timedelta

from .models import OperatorProfile, User


class AuthenticationTests(APITestCase):
    def test_customer_registration_and_login(self):
        response = self.client.post(reverse('register'), {
            'name': 'Test Customer',
            'email': 'customer@example.com',
            'password': 'StrongPass123!',
            'confirm_password': 'StrongPass123!',
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['role'], 'customer')

        login = self.client.post(reverse('login'), {
            'email': 'customer@example.com',
            'password': 'StrongPass123!',
        }, format='json')
        self.assertEqual(login.status_code, 200)
        self.assertIn('access', login.data)
        self.assertIn('refresh', login.data)

    def test_duplicate_email_rejected(self):
        User.objects.create_user(email='duplicate@example.com', password='StrongPass123!')
        response = self.client.post(reverse('register'), {
            'name': 'Duplicate User',
            'email': 'duplicate@example.com',
            'password': 'StrongPass123!',
            'confirm_password': 'StrongPass123!',
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_operator_registration_and_admin_approval(self):
        registration = self.client.post(reverse('operator-register'), {
            'operator_name': 'Test Operator',
            'contact_number': '1234567890',
            'email': 'operator@example.com',
            'password': 'StrongPass123!',
            'confirm_password': 'StrongPass123!',
        }, format='json')
        self.assertEqual(registration.status_code, 201)
        operator = User.objects.get(email='operator@example.com')
        profile = OperatorProfile.objects.get(user=operator)
        self.assertEqual(profile.approval_status, 'pending')

        admin = User.objects.create_superuser(email='admin@example.com', password='StrongPass123!')
        login = self.client.post(reverse('login'), {
            'email': 'admin@example.com',
            'password': 'StrongPass123!',
        }, format='json')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        approval = self.client.post(reverse('operator-approve', args=[profile.id]), {}, format='json')
        self.assertEqual(approval.status_code, 200)
        profile.refresh_from_db()
        self.assertEqual(profile.approval_status, 'approved')

    def test_customer_cannot_list_users(self):
        customer = User.objects.create_user(email='customer2@example.com', password='StrongPass123!', role='customer')
        login = self.client.post(reverse('login'), {'email': customer.email, 'password': 'StrongPass123!'}, format='json')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        response = self.client.get(reverse('user-list'))
        self.assertEqual(response.status_code, 403)


class StageTwoSecurityTests(APITestCase):
    def setUp(self):
        self.password = 'StrongPass123!'

    def login(self, user):
        response = self.client.post(reverse('login'), {
            'email': user.email,
            'password': self.password,
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return response.data

    def create_operator(self, email, status):
        user = User.objects.create_user(
            email=email,
            password=self.password,
            role=User.Role.OPERATOR,
        )
        profile = OperatorProfile.objects.create(
            user=user,
            operator_name=f'Operator {email}',
            contact_number='1234567890',
            approval_status=status,
        )
        return user, profile

    def test_approved_pending_rejected_and_customer_operator_api_access(self):
        approved, _ = self.create_operator('approved@example.com', OperatorProfile.ApprovalStatus.APPROVED)
        pending, _ = self.create_operator('pending@example.com', OperatorProfile.ApprovalStatus.PENDING)
        rejected, _ = self.create_operator('rejected@example.com', OperatorProfile.ApprovalStatus.REJECTED)
        customer = User.objects.create_user(email='customer@example.com', password=self.password, role=User.Role.CUSTOMER)

        self.login(approved)
        self.assertEqual(self.client.get(reverse('operator-me')).status_code, 200)

        self.login(pending)
        self.assertEqual(self.client.get(reverse('operator-me')).status_code, 403)

        self.login(rejected)
        self.assertEqual(self.client.get(reverse('operator-me')).status_code, 403)

        self.login(customer)
        self.assertEqual(self.client.get(reverse('operator-me')).status_code, 403)

    def test_operator_profile_ownership_get_and_patch(self):
        operator_a, profile_a = self.create_operator('a@example.com', OperatorProfile.ApprovalStatus.APPROVED)
        operator_b, profile_b = self.create_operator('b@example.com', OperatorProfile.ApprovalStatus.APPROVED)

        self.login(operator_a)
        own = self.client.get(reverse('operator-detail', args=[profile_a.id]))
        self.assertEqual(own.status_code, 200)
        own_patch = self.client.patch(
            reverse('operator-detail', args=[profile_a.id]),
            {'operator_name': 'Updated A'},
            format='json',
        )
        self.assertEqual(own_patch.status_code, 200)

        other = self.client.get(reverse('operator-detail', args=[profile_b.id]))
        self.assertEqual(other.status_code, 404)
        other_patch = self.client.patch(
            reverse('operator-detail', args=[profile_b.id]),
            {'operator_name': 'Hijacked'},
            format='json',
        )
        self.assertEqual(other_patch.status_code, 404)
        profile_b.refresh_from_db()
        self.assertNotEqual(profile_b.operator_name, 'Hijacked')

    def test_admin_operator_detail_access(self):
        operator, profile = self.create_operator('admin-view@example.com', OperatorProfile.ApprovalStatus.APPROVED)
        admin = User.objects.create_superuser(email='owner-admin@example.com', password=self.password)
        self.login(admin)
        response = self.client.get(reverse('operator-detail', args=[profile.id]))
        self.assertEqual(response.status_code, 200)

    def test_demo_permission_for_demo_and_other_roles(self):
        demo = User.objects.create_user(email='demo@example.com', password=self.password, role=User.Role.DEMO)
        customer = User.objects.create_user(email='demo-customer@example.com', password=self.password, role=User.Role.CUSTOMER)

        self.login(demo)
        self.assertEqual(self.client.get(reverse('demo-area')).status_code, 200)

        self.login(customer)
        self.assertEqual(self.client.get(reverse('demo-area')).status_code, 403)

    def test_admin_user_management_role_active_and_last_admin_protection(self):
        admin = User.objects.create_superuser(email='main-admin@example.com', password=self.password)
        customer = User.objects.create_user(email='managed@example.com', password=self.password, role=User.Role.CUSTOMER)
        self.login(admin)

        self.assertEqual(self.client.get(reverse('user-list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('user-detail', args=[customer.id])).status_code, 200)
        updated = self.client.patch(
            reverse('user-detail', args=[customer.id]),
            {'role': 'demo', 'is_active': False},
            format='json',
        )
        self.assertEqual(updated.status_code, 200)
        customer.refresh_from_db()
        self.assertEqual(customer.role, 'demo')
        self.assertFalse(customer.is_active)

        invalid = self.client.patch(
            reverse('user-detail', args=[customer.id]),
            {'role': 'superuser'},
            format='json',
        )
        self.assertEqual(invalid.status_code, 400)

        last_admin_role = self.client.patch(
            reverse('user-detail', args=[admin.id]),
            {'role': 'customer'},
            format='json',
        )
        self.assertEqual(last_admin_role.status_code, 400)
        last_admin_active = self.client.patch(
            reverse('user-detail', args=[admin.id]),
            {'is_active': False},
            format='json',
        )
        self.assertEqual(last_admin_active.status_code, 400)

    def test_customer_cannot_admin_user_management(self):
        customer = User.objects.create_user(email='no-admin@example.com', password=self.password, role=User.Role.CUSTOMER)
        self.login(customer)
        self.assertEqual(self.client.get(reverse('user-list')).status_code, 403)
        self.assertEqual(self.client.patch(reverse('user-detail', args=[customer.id]), {'role': 'admin'}, format='json').status_code, 403)

    def test_logout_own_invalid_expired_other_blacklisted_and_reuse(self):
        user_a = User.objects.create_user(email='logout-a@example.com', password=self.password)
        user_b = User.objects.create_user(email='logout-b@example.com', password=self.password)
        tokens_a = self.login(user_a)
        tokens_b = self.login(user_b)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens_a['access']}")

        other = self.client.post(reverse('logout'), {'refresh': tokens_b['refresh']}, format='json')
        self.assertEqual(other.status_code, 403)

        invalid = self.client.post(reverse('logout'), {'refresh': 'not-a-token'}, format='json')
        self.assertEqual(invalid.status_code, 401)

        expired = RefreshToken.for_user(user_a)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        expired_response = self.client.post(reverse('logout'), {'refresh': str(expired)}, format='json')
        self.assertEqual(expired_response.status_code, 401)

        success = self.client.post(reverse('logout'), {'refresh': tokens_a['refresh']}, format='json')
        self.assertEqual(success.status_code, 200)

        blacklisted = self.client.post(reverse('logout'), {'refresh': tokens_a['refresh']}, format='json')
        self.assertEqual(blacklisted.status_code, 401)

        reuse = self.client.post('/api/v1/auth/token/refresh/', {'refresh': tokens_a['refresh']}, format='json')
        self.assertIn(reuse.status_code, (400, 401))
