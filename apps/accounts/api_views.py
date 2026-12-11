"""Django REST Framework authentication and user management API views."""

from django.contrib.auth import login, logout, update_session_auth_hash
from django.urls import reverse
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView, exception_handler

from apps.accounts.models import User
from apps.accounts.permissions import IsAdminRole
from apps.accounts.rate_limit import (
    clear_failed_logins,
    is_login_rate_limited,
    record_failed_login,
)
from apps.accounts.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    PassengerRegisterSerializer,
    ProfileUpdateSerializer,
    UserPublicSerializer,
)


def api_success(message: str, data=None, status_code: int = status.HTTP_200_OK) -> Response:
    """Return a consistent JSON success envelope."""
    payload = {
        'success': True,
        'message': message,
        'data': data if data is not None else {},
    }
    return Response(payload, status=status_code)


def api_error(message: str, errors=None, status_code: int = status.HTTP_400_BAD_REQUEST) -> Response:
    """Return a consistent JSON error envelope."""
    payload = {
        'success': False,
        'message': message,
        'errors': errors if errors is not None else {},
    }
    return Response(payload, status=status_code)


def custom_api_exception_handler(exc, context):
    """Wrap DRF framework exceptions into the standard JSON error envelope."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail_msg = 'Request could not be processed.'
    if isinstance(response.data, dict) and 'detail' in response.data:
        detail_msg = str(response.data['detail'])

    response.data = {
        'success': False,
        'message': detail_msg,
        'errors': response.data,
    }
    return response


class RegisterAPIView(APIView):
    """POST /api/accounts/register/ — Register a new PASSENGER account."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PassengerRegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message='Registration failed. Please check the submitted fields.',
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        user = serializer.save()
        return api_success(
            message='Passenger registration successful.',
            data={'user': UserPublicSerializer(user).data},
            status_code=status.HTTP_201_CREATED,
        )


class LoginAPIView(APIView):
    """POST /api/accounts/login/ — Authenticate by email/password using Django session."""

    permission_classes = [AllowAny]

    def post(self, request):
        raw_email = (request.data.get('email') or '').strip().lower()
        is_limited, retry_seconds = is_login_rate_limited(request, raw_email)
        if is_limited:
            return api_error(
                message='Too many failed login attempts. Please try again later.',
                errors={'retry_after_seconds': retry_seconds},
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        serializer = LoginSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            record_failed_login(request, raw_email)
            # Surface inactive account distinctly when password matched an inactive user
            error_codes = serializer.errors.get('non_field_errors', [])
            is_inactive = any(getattr(err, 'code', '') == 'inactive' for err in error_codes)
            http_status = status.HTTP_403_FORBIDDEN if is_inactive else status.HTTP_401_UNAUTHORIZED
            return api_error(
                message='Authentication failed.',
                errors=serializer.errors,
                status_code=http_status,
            )

        user = serializer.validated_data['user']
        clear_failed_logins(request, user.email)
        login(request, user)

        return api_success(
            message='Login successful.',
            data={
                'user': UserPublicSerializer(user).data,
                'dashboard_url': reverse(user.get_dashboard_url_name()),
            },
            status_code=status.HTTP_200_OK,
        )


class LogoutAPIView(APIView):
    """POST /api/accounts/logout/ — Clear the authenticated Django session."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return api_success(
            message='Logout successful. Session has been cleared.',
            status_code=status.HTTP_200_OK,
        )


class ProfileAPIView(APIView):
    """GET /api/accounts/profile/ — Return the authenticated user's profile."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return api_success(
            message='Profile retrieved successfully.',
            data={'user': UserPublicSerializer(request.user).data},
            status_code=status.HTTP_200_OK,
        )


class ProfileUpdateAPIView(APIView):
    """PUT/PATCH /api/accounts/profile/update/ — Update name and phone_number only."""

    permission_classes = [IsAuthenticated]

    def put(self, request):
        return self._update_profile(request, partial=False)

    def patch(self, request):
        return self._update_profile(request, partial=True)

    def _update_profile(self, request, partial: bool):
        serializer = ProfileUpdateSerializer(
            instance=request.user,
            data=request.data,
            partial=partial,
        )
        if not serializer.is_valid():
            return api_error(
                message='Profile update failed.',
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        serializer.save()
        return api_success(
            message='Profile updated successfully.',
            data={'user': UserPublicSerializer(request.user).data},
            status_code=status.HTTP_200_OK,
        )


class ChangePasswordAPIView(APIView):
    """POST /api/accounts/change-password/ — Update password with current-password check."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return api_error(
                message='Password change failed.',
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save(update_fields=['password'])
        update_session_auth_hash(request, request.user)

        return api_success(
            message='Password updated successfully.',
            status_code=status.HTTP_200_OK,
        )


class AdminUserDirectoryAPIView(APIView):
    """GET /api/accounts/admin/users/ — Admin-only user directory endpoint."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        users = User.objects.all().order_by('-date_joined')[:100]
        return api_success(
            message='User directory retrieved successfully.',
            data={'users': UserPublicSerializer(users, many=True).data},
            status_code=status.HTTP_200_OK,
        )
