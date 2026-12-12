from django.shortcuts import render

# Create your views here.
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import OperatorProfile, User
from .permissions import IsAdminRole, IsApprovedOperator
from .serializers import (
    CustomerRegistrationSerializer,
    EmailTokenObtainPairSerializer,
    OperatorProfileSerializer,
    OperatorRegistrationSerializer,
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
            RefreshToken(refresh_token).blacklist()
        except Exception:
            return Response({'detail': 'Invalid refresh token.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'detail': 'Successfully logged out.'}, status=status.HTTP_200_OK)


class DemoAreaView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != User.Role.DEMO:
            return Response({'detail': 'You are not authorized for the demo area.'}, status=status.HTTP_403_FORBIDDEN)
        return Response({'status': 'Authorized demo area', 'email': request.user.email})


class UserListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        return Response(UserSerializer(User.objects.all(), many=True).data)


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


class OperatorDetailView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request, pk):
        try:
            profile = OperatorProfile.objects.select_related('user').get(pk=pk)
        except OperatorProfile.DoesNotExist:
            return Response({'detail': 'Operator not found.'}, status=status.HTTP_404_NOT_FOUND)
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
