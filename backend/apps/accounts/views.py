from django.shortcuts import render

# Create your views here.
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import OperatorProfile, User
from .permissions import (
    IsAdminRole,
    IsApprovedOperator,
    IsDemoUser,
    IsOwnerOrAdmin,
)
from .serializers import (
    CustomerRegistrationSerializer,
    EmailTokenObtainPairSerializer,
    OperatorProfileSerializer,
    OperatorRegistrationSerializer,
    AdminUserUpdateSerializer,
    UserSerializer,
)


class CustomerRegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CustomerRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class OperatorRegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = OperatorRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            user = User.objects.create_user(
                email=serializer.validated_data['email'],
                password=serializer.validated_data['password'],
                first_name=serializer.validated_data['operator_name'],
                role=User.Role.OPERATOR,
            )
            profile, created = OperatorProfile.objects.get_or_create(
                user=user,
                defaults={
                    'operator_name': serializer.validated_data['operator_name'],
                    'contact_number': serializer.validated_data['contact_number'],
                    'approval_status': OperatorProfile.ApprovalStatus.PENDING,
                },
            )
            if not created:
                raise RuntimeError('Duplicate OperatorProfile prevented')
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class EmailTokenView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response({'detail': 'Refresh token is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            refresh = RefreshToken(refresh_token)
            refresh.check_blacklist()
            token_user_id = refresh.get('user_id')
        except TokenError:
            return Response({'detail': 'Invalid, expired, or already blacklisted refresh token.'}, status=status.HTTP_401_UNAUTHORIZED)
        if token_user_id is None or str(token_user_id) != str(request.user.id):
            return Response({'detail': 'Refresh token does not belong to the authenticated user.'}, status=status.HTTP_403_FORBIDDEN)
        try:
            refresh.blacklist()
        except TokenError:
            return Response({'detail': 'Invalid, expired, or already blacklisted refresh token.'}, status=status.HTTP_401_UNAUTHORIZED)
        return Response({'detail': 'Successfully logged out.'}, status=status.HTTP_200_OK)


class DemoAreaView(APIView):
    permission_classes = [IsAuthenticated, IsDemoUser]

    def get(self, request):
        return Response({'status': 'Authorized demo area', 'email': request.user.email})


class UserListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        return Response(UserSerializer(User.objects.all(), many=True).data)


class UserDetailView(APIView):
    permission_classes = [IsAdminRole]

    def get_object(self, pk):
        try:
            return User.objects.get(pk=pk)
        except User.DoesNotExist:
            return None

    def get(self, request, pk):
        user = self.get_object(pk)
        if user is None:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(UserSerializer(user).data)

    def patch(self, request, pk):
        user = self.get_object(pk)
        if user is None:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        requested_role = request.data.get('role', user.role)
        requested_active = request.data.get('is_active', user.is_active)

        if user.id == request.user.id:
            if requested_role != user.role:
                return Response({'detail': 'Administrators cannot change their own role.'}, status=status.HTTP_400_BAD_REQUEST)
            if requested_active is False:
                return Response({'detail': 'Administrators cannot deactivate their own account.'}, status=status.HTTP_400_BAD_REQUEST)

        if 'role' in request.data and requested_role not in dict(User.Role.choices):
            return Response({'detail': 'Invalid role.'}, status=status.HTTP_400_BAD_REQUEST)
        if 'is_active' in request.data and not isinstance(requested_active, bool):
            return Response({'detail': 'is_active must be true or false.'}, status=status.HTTP_400_BAD_REQUEST)

        role_removed_admin = (
            user.role == User.Role.ADMIN
            and user.is_active
            and requested_role != User.Role.ADMIN
        )
        admin_would_be_deactivated = (
            user.role == User.Role.ADMIN
            and user.is_active
            and requested_active is False
        )
        if role_removed_admin or admin_would_be_deactivated:
            remaining_admins = User.objects.filter(
                role=User.Role.ADMIN,
                is_active=True,
            ).exclude(pk=user.pk).count()
            if remaining_admins == 0:
                return Response(
                    {'detail': 'The last active administrator cannot be demoted or deactivated.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        serializer = AdminUserUpdateSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(user).data)


class OperatorListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        profiles = OperatorProfile.objects.select_related('user').all()
        return Response(OperatorProfileSerializer(profiles, many=True).data)


class OperatorPendingListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        profiles = OperatorProfile.objects.select_related('user').filter(
            approval_status=OperatorProfile.ApprovalStatus.PENDING
        )
        return Response(OperatorProfileSerializer(profiles, many=True).data)


class OperatorMeView(APIView):
    permission_classes = [IsApprovedOperator]

    def get_profile(self, request):
        try:
            return request.user.operator_profile
        except OperatorProfile.DoesNotExist:
            return None

    def get(self, request):
        profile = self.get_profile(request)
        if profile is None:
            return Response({'detail': 'Operator profile not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(OperatorProfileSerializer(profile).data)

    def patch(self, request):
        profile = self.get_profile(request)
        if profile is None:
            return Response({'detail': 'Operator profile not found.'}, status=status.HTTP_404_NOT_FOUND)
        mutable_fields = {
            key: value
            for key, value in request.data.items()
            if key in ('operator_name', 'contact_number')
        }
        if not mutable_fields:
            return Response({'detail': 'No editable profile fields were supplied.'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = OperatorProfileSerializer(profile, data=mutable_fields, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(OperatorProfileSerializer(profile).data)


class OperatorDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_profile(self, request, pk):
        try:
            profile = OperatorProfile.objects.select_related('user').get(pk=pk)
        except OperatorProfile.DoesNotExist:
            return None
        if request.user.role != User.Role.ADMIN:
            if not IsApprovedOperator().has_permission(request, self):
                return None
        if not IsOwnerOrAdmin().has_object_permission(request, self, profile):
            return None
        return profile

    def get(self, request, pk):
        profile = self.get_profile(request, pk)
        if profile is None:
            return Response({'detail': 'Operator not found or access denied.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(OperatorProfileSerializer(profile).data)

    def patch(self, request, pk):
        profile = self.get_profile(request, pk)
        if profile is None:
            return Response({'detail': 'Operator not found or access denied.'}, status=status.HTTP_404_NOT_FOUND)
        mutable_fields = {
            key: value
            for key, value in request.data.items()
            if key in ('operator_name', 'contact_number')
        }
        if not mutable_fields:
            return Response({'detail': 'No editable profile fields were supplied.'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = OperatorProfileSerializer(profile, data=mutable_fields, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(OperatorProfileSerializer(profile).data)


class OperatorApproveView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        try:
            profile = OperatorProfile.objects.select_related('user').get(pk=pk)
        except OperatorProfile.DoesNotExist:
            return Response({'detail': 'Operator not found.'}, status=status.HTTP_404_NOT_FOUND)
        profile.approval_status = OperatorProfile.ApprovalStatus.APPROVED
        profile.rejection_reason = ''
        profile.save(update_fields=['approval_status', 'rejection_reason', 'updated_at'])
        return Response(OperatorProfileSerializer(profile).data)


class OperatorRejectView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        try:
            profile = OperatorProfile.objects.select_related('user').get(pk=pk)
        except OperatorProfile.DoesNotExist:
            return Response({'detail': 'Operator not found.'}, status=status.HTTP_404_NOT_FOUND)
        profile.approval_status = OperatorProfile.ApprovalStatus.REJECTED
        profile.rejection_reason = request.data.get('reason', '').strip()
        profile.save(update_fields=['approval_status', 'rejection_reason', 'updated_at'])
        return Response(OperatorProfileSerializer(profile).data)


class OperatorDeactivateView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        try:
            profile = OperatorProfile.objects.select_related('user').get(pk=pk)
        except OperatorProfile.DoesNotExist:
            return Response({'detail': 'Operator not found.'}, status=status.HTTP_404_NOT_FOUND)
        action = request.data.get('is_active')
        if not isinstance(action, bool):
            return Response({'detail': 'is_active must be true or false.'}, status=status.HTTP_400_BAD_REQUEST)
        profile.user.is_active = action
        profile.user.save(update_fields=['is_active'])
        return Response(OperatorProfileSerializer(profile).data)
