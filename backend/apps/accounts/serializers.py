from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import OperatorProfile, User


class UserSerializer(serializers.ModelSerializer):
    operator_profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'role', 'is_active', 'operator_profile')

    def get_operator_profile(self, obj):
        profile = getattr(obj, 'operator_profile', None)
        if not profile:
            return None
        return {
            'operator_name': profile.operator_name,
            'contact_number': profile.contact_number,
            'approval_status': profile.approval_status,
            'rejection_reason': profile.rejection_reason,
        }


class CustomerRegistrationSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return value.lower()

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        validate_password(attrs['password'])
        return attrs

    def create(self, validated_data):
        name = validated_data['name'].strip()
        parts = name.split(maxsplit=1)
        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=parts[0],
            last_name=parts[1] if len(parts) > 1 else '',
            role=User.Role.CUSTOMER,
        )
        return user


class OperatorRegistrationSerializer(serializers.Serializer):
    operator_name = serializers.CharField(max_length=255)
    contact_number = serializers.CharField(max_length=30)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return value.lower()

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        validate_password(attrs['password'])
        return attrs


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = 'email'

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if not self.user.is_active:
            raise serializers.ValidationError('This account is inactive.')
        return attrs


class OperatorProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    is_active = serializers.BooleanField(source='user.is_active', read_only=True)

    class Meta:
        model = OperatorProfile
        fields = (
            'id', 'email', 'operator_name', 'contact_number',
            'approval_status', 'rejection_reason', 'is_active',
            'created_at', 'updated_at',
        )


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('role', 'is_active')

    def validate_role(self, value):
        if value not in dict(User.Role.choices):
            raise serializers.ValidationError('Invalid role.')
        return value
