from django.test import TestCase

# Create your tests here.
from django.urls import reverse
from rest_framework.test import APITestCase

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
