"""Operator-owned bus inventory and seat-layout models."""

from django.db import models
from django.core.validators import MinValueValidator

from apps.operators.models import OperatorProfile


class Bus(models.Model):
    class BusType(models.TextChoices):
        AC = 'AC', 'Air Conditioned'
        NON_AC = 'NON_AC', 'Non Air Conditioned'
        SLEEPER = 'SLEEPER', 'Sleeper'
        SEMI_SLEEPER = 'SEMI_SLEEPER', 'Semi-Sleeper'
        MINI = 'MINI', 'Mini Bus'

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        INACTIVE = 'INACTIVE', 'Inactive'
        MAINTENANCE = 'MAINTENANCE', 'Maintenance'
        UNAVAILABLE = 'UNAVAILABLE', 'Unavailable'
        RETIRED = 'RETIRED', 'Retired'

    operator = models.ForeignKey(
        OperatorProfile,
        on_delete=models.CASCADE,
        related_name='buses',
    )
    registration_number = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=120)
    bus_type = models.CharField(max_length=20, choices=BusType.choices, default=BusType.NON_AC)
    total_seats = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    seat_layout = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    route = models.ForeignKey(
        'routes.Route',
        on_delete=models.PROTECT,
        related_name='assigned_buses',
        null=True,
        blank=True,
    )
    amenities = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'buses_bus'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['operator', 'status'], name='idx_bus_operator_status'),
        ]

    def __str__(self):
        return f'{self.registration_number} - {self.name}'


class Fleet(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        INACTIVE = 'INACTIVE', 'Inactive'
        MAINTENANCE = 'MAINTENANCE', 'Maintenance'

    operator = models.ForeignKey(
        OperatorProfile,
        on_delete=models.CASCADE,
        related_name='fleets',
    )
    name = models.CharField(max_length=120)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    description = models.CharField(max_length=300, blank=True, default='')
    buses = models.ManyToManyField(Bus, related_name='fleets', blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'buses_fleet'
        ordering = ['name', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['operator', 'name'],
                name='uniq_fleet_operator_name',
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if not self.name.strip():
            raise ValidationError({'name': 'Fleet name is required.'})

    def __str__(self):
        return f'{self.name} - {self.operator.company_name}'
