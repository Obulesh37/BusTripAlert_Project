"""Automated tests for Stage 1 (CORS, Health) & Stage 2 (JWT, Refresh, Protected Demo Login)."""

from datetime import timedelta

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from apps.accounts.models import User
from apps.accounts.serializers import issue_jwt_tokens_for_user
from apps.geography.models import BusStop, State


class HealthAndCORSTests(TestCase):
    """Verify backend health readiness endpoint and CORS configuration."""

    def setUp(self):
        self.api_client = APIClient()

    def test_health_endpoint_reports_db_connected_and_cors_headers(self):
        resp = self.api_client.get(
            reverse('api_health'),
            HTTP_ORIGIN='http://localhost:5173',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(resp.data['success'])
        self.assertEqual(resp.data['data']['status'], 'ok')
        self.assertEqual(resp.data['data']['application_name'], 'BusTripAlert')
        self.assertEqual(resp.data['data']['api_version'], 'v1')
        self.assertEqual(resp.data['data']['database'], 'connected')
        self.assertEqual(resp.headers.get('Access-Control-Allow-Origin'), 'http://localhost:5173')

    def test_versioned_health_endpoint_is_available(self):
        resp = self.api_client.get(
            reverse('api_v1_health'),
            HTTP_ORIGIN='http://localhost:5173',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(resp.data['success'])


class JWTAuthAndRefreshTests(TestCase):
    """Verify JWT token issuance, Bearer authentication, refresh rotation, and logout blacklisting."""

    def setUp(self):
        cache.clear()
        self.api_client = APIClient()
        self.passenger = User.objects.create_user(
            email='jwt.passenger@example.com',
            password='JwtStrongPass!2026',
            name='JWT Passenger',
            role=User.Role.PASSENGER,
        )

    def test_jwt_obtain_bearer_access_refresh_rotation_and_logout_blacklist(self):
        token_resp = self.api_client.post(
            reverse('accounts_api:token_obtain'),
            data={'email': self.passenger.email, 'password': 'JwtStrongPass!2026'},
            format='json',
        )
        self.assertEqual(token_resp.status_code, status.HTTP_200_OK)
        access = token_resp.data['data']['access']
        refresh = token_resp.data['data']['refresh']
        self.assertTrue(access)
        self.assertTrue(refresh)

        # Authenticate with Bearer access token
        bearer_client = APIClient()
        bearer_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        profile_resp = bearer_client.get(reverse('accounts_api:profile'))
        self.assertEqual(profile_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_resp.data['data']['user']['email'], self.passenger.email)

        # Refresh token returns new pair and blacklists the old refresh token
        refresh_resp = self.api_client.post(
            reverse('accounts_api:token_refresh'),
            data={'refresh': refresh},
            format='json',
        )
        self.assertEqual(refresh_resp.status_code, status.HTTP_200_OK)
        new_access = refresh_resp.data['data']['access']
        new_refresh = refresh_resp.data['data']['refresh']
        self.assertNotEqual(new_refresh, refresh)

        # Old refresh token cannot be reused
        reused_resp = self.api_client.post(
            reverse('accounts_api:token_refresh'),
            data={'refresh': refresh},
            format='json',
        )
        self.assertEqual(reused_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        # Logout with refresh token blacklists the rotated token
        bearer_client.credentials(HTTP_AUTHORIZATION=f'Bearer {new_access}')
        logout_resp = bearer_client.post(
            reverse('accounts_api:logout'),
            data={'refresh': new_refresh},
            format='json',
        )
        self.assertEqual(logout_resp.status_code, status.HTTP_200_OK)

        after_logout_refresh = self.api_client.post(
            reverse('accounts_api:token_refresh'),
            data={'refresh': new_refresh},
            format='json',
        )
        self.assertEqual(after_logout_refresh.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cookie_transport_login_refresh_and_logout(self):
        client = APIClient(enforce_csrf_checks=True)
        csrf_response = client.get(reverse('accounts_api:csrf_token'))
        self.assertEqual(csrf_response.status_code, status.HTTP_200_OK)
        csrf_token = csrf_response.data['data']['csrf_token']
        expired_access = AccessToken.for_user(self.passenger)
        expired_access.set_exp(lifetime=timedelta(seconds=-1))
        expired_authorization = f'Bearer {expired_access}'
        csrf_headers = {
            'HTTP_X_CSRFTOKEN': csrf_token,
            'HTTP_X_REFRESH_TOKEN_TRANSPORT': 'cookie',
        }

        login_response = client.post(
            reverse('accounts_api:token_obtain'),
            data={
                'email': self.passenger.email,
                'password': 'JwtStrongPass!2026',
            },
            format='json',
            HTTP_AUTHORIZATION=expired_authorization,
            **csrf_headers,
        )
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        self.assertTrue(login_response.data['data']['access'])
        self.assertNotIn('refresh', login_response.data['data'])
        self.assertNotIn('tokens', login_response.data['data'])

        refresh_cookie = client.cookies['bta_refresh_token']
        self.assertTrue(refresh_cookie['httponly'])
        self.assertEqual(refresh_cookie['samesite'], 'Lax')
        original_refresh = refresh_cookie.value
        access = login_response.data['data']['access']
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        profile_response = client.get(reverse('accounts_api:profile'))
        self.assertEqual(profile_response.status_code, status.HTTP_200_OK)

        client.credentials(HTTP_AUTHORIZATION=expired_authorization)
        refresh_response = client.post(
            reverse('accounts_api:token_refresh'),
            data={},
            format='json',
            **csrf_headers,
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        self.assertNotIn('refresh', refresh_response.data['data'])
        self.assertNotEqual(client.cookies['bta_refresh_token'].value, original_refresh)

        new_refresh = client.cookies['bta_refresh_token'].value
        client.credentials(HTTP_AUTHORIZATION=expired_authorization)
        logout_response = client.post(
            reverse('accounts_api:logout'),
            data={},
            format='json',
            **csrf_headers,
        )
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)
        self.assertEqual(client.cookies['bta_refresh_token'].value, '')

        reuse_response = APIClient().post(
            reverse('accounts_api:token_refresh'),
            data={'refresh': new_refresh},
            format='json',
        )
        self.assertEqual(reuse_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cookie_transport_clears_expired_refresh_cookie(self):
        client = APIClient(enforce_csrf_checks=True)
        csrf_response = client.get(reverse('accounts_api:csrf_token'))
        csrf_token = csrf_response.data['data']['csrf_token']
        expired = RefreshToken.for_user(self.passenger)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        client.cookies['bta_refresh_token'] = str(expired)

        response = client.post(
            reverse('accounts_api:token_refresh'),
            data={},
            format='json',
            HTTP_X_CSRFTOKEN=csrf_token,
            HTTP_X_REFRESH_TOKEN_TRANSPORT='cookie',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(client.cookies['bta_refresh_token'].value, '')

    def test_session_login_ignores_expired_bearer_authorization(self):
        expired_access = AccessToken.for_user(self.passenger)
        expired_access.set_exp(lifetime=timedelta(seconds=-1))

        response = self.api_client.post(
            reverse('accounts_api:login'),
            data={
                'email': self.passenger.email,
                'password': 'JwtStrongPass!2026',
            },
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {expired_access}',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

    def test_cookie_transport_requires_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        response = client.post(
            reverse('accounts_api:token_obtain'),
            data={
                'email': self.passenger.email,
                'password': 'JwtStrongPass!2026',
            },
            format='json',
            HTTP_X_REFRESH_TOKEN_TRANSPORT='cookie',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_jwt_login_rate_limit_blocks_after_five_failures(self):
        for _ in range(5):
            self.api_client.post(
                reverse('accounts_api:token_obtain'),
                data={
                    'email': self.passenger.email,
                    'password': 'IncorrectPass!2026',
                },
                format='json',
            )
        blocked = self.api_client.post(
            reverse('accounts_api:token_obtain'),
            data={
                'email': self.passenger.email,
                'password': 'JwtStrongPass!2026',
            },
            format='json',
        )
        self.assertEqual(blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_expired_access_token_cannot_authenticate_protected_endpoint(self):
        access = AccessToken.for_user(self.passenger)
        access.set_exp(lifetime=timedelta(seconds=-1))
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        response = client.get(reverse('accounts_api:profile'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        client.credentials(HTTP_AUTHORIZATION='Bearer invalid-access-token')
        invalid_response = client.get(reverse('accounts_api:profile'))
        self.assertEqual(invalid_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rejects_expired_invalid_tampered_and_blacklisted_tokens(self):
        expired = RefreshToken.for_user(self.passenger)
        expired.set_exp(lifetime=timedelta(seconds=-1))

        valid = issue_jwt_tokens_for_user(self.passenger)['refresh']
        header, payload, signature = valid.split('.')
        tampered_signature = ('A' if signature[0] != 'A' else 'B') + signature[1:]
        tampered = '.'.join((header, payload, tampered_signature))

        blacklisted = RefreshToken.for_user(self.passenger)
        blacklisted.blacklist()

        for token in (str(expired), 'not-a-refresh-token', tampered, str(blacklisted)):
            with self.subTest(token=token[:20]):
                response = self.api_client.post(
                    reverse('accounts_api:token_refresh'),
                    data={'refresh': token},
                    format='json',
                )
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rejects_tokens_without_a_user_subject(self):
        refresh = RefreshToken.for_user(self.passenger)
        del refresh['user_id']

        response = self.api_client.post(
            reverse('accounts_api:token_refresh'),
            data={'refresh': str(refresh)},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_cannot_refresh_another_users_token(self):
        other_user = User.objects.create_user(
            email='jwt.other@example.com',
            password='JwtStrongPass!2026',
            name='Other JWT User',
        )
        passenger_tokens = issue_jwt_tokens_for_user(self.passenger)
        other_tokens = issue_jwt_tokens_for_user(other_user)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {passenger_tokens['access']}")

        response = client.post(
            reverse('accounts_api:token_refresh'),
            data={'refresh': other_tokens['refresh']},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_identity_comes_from_signed_subject_not_request_fields(self):
        other_user = User.objects.create_user(
            email='jwt.other@example.com',
            password='OtherJwtPass!2026',
            name='Other JWT User',
            role=User.Role.ADMIN,
        )

        impersonation_attempt = self.api_client.post(
            reverse('accounts_api:token_obtain'),
            data={
                'email': other_user.email,
                'password': 'JwtStrongPass!2026',
                'user_id': other_user.pk,
                'role': User.Role.ADMIN,
            },
            format='json',
        )
        self.assertEqual(impersonation_attempt.status_code, status.HTTP_401_UNAUTHORIZED)

        response = self.api_client.post(
            reverse('accounts_api:token_obtain'),
            data={
                'email': self.passenger.email,
                'password': 'JwtStrongPass!2026',
                'user_id': other_user.pk,
                'account_id': other_user.pk,
                'target_email': other_user.email,
                'role': User.Role.ADMIN,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        refresh = RefreshToken(response.data['data']['refresh'])
        self.assertEqual(str(refresh['user_id']), str(self.passenger.pk))
        self.assertEqual(refresh['email'], self.passenger.email)
        self.assertEqual(refresh['role'], User.Role.PASSENGER)

    def test_logout_does_not_revoke_another_users_refresh_token(self):
        other_user = User.objects.create_user(
            email='jwt.other@example.com',
            password='JwtStrongPass!2026',
            name='Other JWT User',
        )
        passenger_tokens = issue_jwt_tokens_for_user(self.passenger)
        other_refresh = issue_jwt_tokens_for_user(other_user)['refresh']
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {passenger_tokens['access']}")

        logout_response = client.post(
            reverse('accounts_api:logout'),
            data={'refresh': other_refresh},
            format='json',
        )
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)

        refresh_response = self.api_client.post(
            reverse('accounts_api:token_refresh'),
            data={'refresh': other_refresh},
            format='json',
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)

    def test_role_change_does_not_preserve_old_privileges_after_refresh(self):
        admin = User.objects.create_user(
            email='jwt.admin@example.com',
            password='JwtStrongPass!2026',
            name='JWT Admin',
            role=User.Role.ADMIN,
            is_staff=True,
        )
        refresh = issue_jwt_tokens_for_user(admin)['refresh']
        admin.role = User.Role.PASSENGER
        admin.is_staff = False
        admin.save(update_fields=['role', 'is_staff'])

        response = self.api_client.post(
            reverse('accounts_api:token_refresh'),
            data={'refresh': refresh},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['data']['access']}")
        protected_response = client.get(reverse('accounts_api:admin_users'))
        self.assertEqual(protected_response.status_code, status.HTTP_403_FORBIDDEN)


class ProtectedInternalDemoLoginTests(TestCase):
    """Verify internal demo login key protection, role gates, and demo status endpoints."""

    def setUp(self):
        cache.clear()
        self.api_client = APIClient()
        self.demo_login_url = reverse('demo_api:login')
        self.demo_status_url = reverse('demo_api:status')

        self.demo_user = User.objects.create_user(
            email='internal.demo@bustripalert.com',
            password='DemoStrongPass!2026',
            name='Internal Demo Presenter',
            role=User.Role.DEMO,
        )
        self.passenger = User.objects.create_user(
            email='regular.passenger@example.com',
            password='StrongPass!2026',
            name='Regular Passenger',
            role=User.Role.PASSENGER,
        )

    @override_settings(DEMO_LOGIN_ENABLED=False, INTERNAL_DEMO_LOGIN_KEY='secret-demo-key')
    def test_demo_login_blocked_when_disabled(self):
        resp = self.api_client.post(
            self.demo_login_url,
            data={'email': self.demo_user.email, 'password': 'DemoStrongPass!2026'},
            HTTP_X_DEMO_INTERNAL_KEY='secret-demo-key',
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(DEMO_LOGIN_ENABLED=True, INTERNAL_DEMO_LOGIN_KEY='secret-demo-key')
    def test_demo_login_requires_valid_internal_key_and_demo_role(self):
        # Missing key -> 403
        no_key = self.api_client.post(
            self.demo_login_url,
            data={'email': self.demo_user.email, 'password': 'DemoStrongPass!2026'},
            format='json',
        )
        self.assertEqual(no_key.status_code, status.HTTP_403_FORBIDDEN)

        # Wrong key -> 403
        bad_key = self.api_client.post(
            self.demo_login_url,
            data={'email': self.demo_user.email, 'password': 'DemoStrongPass!2026'},
            HTTP_X_DEMO_INTERNAL_KEY='wrong-key',
            format='json',
        )
        self.assertEqual(bad_key.status_code, status.HTTP_403_FORBIDDEN)

        # Passenger credentials rejected even with valid key -> 403
        passenger_attempt = self.api_client.post(
            self.demo_login_url,
            data={'email': self.passenger.email, 'password': 'StrongPass!2026'},
            HTTP_X_DEMO_INTERNAL_KEY='secret-demo-key',
            format='json',
        )
        self.assertEqual(passenger_attempt.status_code, status.HTTP_403_FORBIDDEN)

        # Valid DEMO user + valid internal key -> 200 + JWT tokens
        ok_resp = self.api_client.post(
            self.demo_login_url,
            data={'email': self.demo_user.email, 'password': 'DemoStrongPass!2026'},
            HTTP_X_DEMO_INTERNAL_KEY='secret-demo-key',
            format='json',
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(ok_resp.data['data']['internal_demo'])
        access = ok_resp.data['data']['access']

        # Demo user can access protected /api/demo/status/
        demo_client = APIClient()
        demo_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        status_resp = demo_client.get(self.demo_status_url)
        self.assertEqual(status_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(status_resp.data['data']['capabilities']['isolated_demo_mode'])

        # Regular passenger is blocked from /api/demo/status/ and /demo/dashboard/
        self.api_client.force_authenticate(user=self.passenger)
        self.assertEqual(self.api_client.get(self.demo_status_url).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_login(self.passenger)
        self.assertEqual(self.client.get(reverse('demo:dashboard')).status_code, 403)


class ProjectInitializationTests(TestCase):
    def test_initialize_project_is_repeat_safe_and_imports_no_verified_records(self):
        call_command('initialize_project', verbosity=0)
        first_stop_count = BusStop.objects.count()

        call_command('initialize_project', verbosity=0)
        second_stop_count = BusStop.objects.count()

        self.assertEqual(first_stop_count, second_stop_count)
        self.assertGreater(second_stop_count, 0)
        telangana = State.objects.get(name='Telangana')
        self.assertEqual(telangana.code, 'IN-TS')
        self.assertEqual(telangana.source_type, 'OpenStreetMap')
        self.assertFalse(
            BusStop.objects.filter(is_verified=True).exists()
        )
