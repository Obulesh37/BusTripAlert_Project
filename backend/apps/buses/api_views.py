from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.accounts.api_views import api_error, api_success
from apps.accounts.permissions import IsAdminRole, IsOperator
from apps.buses.models import Bus, Fleet
from apps.buses.serializers import BusSerializer, FleetSerializer
from apps.operators.permissions import IsApprovedOperator


class BusListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.request.method == 'GET':
            return super().get_permissions()
        return [IsAuthenticated(), IsOperator(), IsApprovedOperator()]

    def get(self, request):
        if request.user.is_admin_role:
            buses = Bus.objects.select_related('operator').all()
        elif request.user.is_operator:
            buses = Bus.objects.select_related('operator').filter(operator__user=request.user)
        else:
            buses = Bus.objects.select_related('operator').filter(is_active=True)
        return api_success('Buses retrieved successfully.', {'buses': BusSerializer(buses, many=True).data})

    def post(self, request):
        serializer = BusSerializer(
            data=request.data,
            context={'operator': request.user.operator_profile},
        )
        if not serializer.is_valid():
            return api_error('Bus creation failed.', serializer.errors, 400)
        bus = serializer.save(operator=request.user.operator_profile)
        return api_success('Bus created successfully.', {'bus': BusSerializer(bus).data}, 201)


class BusDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if (
            self.request.method in ('PATCH', 'PUT', 'DELETE')
            and not getattr(self.request.user, 'is_admin_role', False)
        ):
            return [IsAuthenticated(), IsOperator(), IsApprovedOperator()]
        return super().get_permissions()

    def _get_bus(self, request, pk):
        bus = Bus.objects.select_related('operator', 'operator__user').filter(pk=pk).first()
        if bus is None:
            return None
        if not request.user.is_admin_role and bus.operator.user_id != request.user.id:
            return Response(status=403)
        return bus

    def get(self, request, pk):
        bus = self._get_bus(request, pk)
        if isinstance(bus, Response):
            return api_error('You do not have permission to access this bus.', status_code=403)
        if bus is None:
            return api_error('Bus not found.', status_code=404)
        return api_success('Bus retrieved successfully.', {'bus': BusSerializer(bus).data})

    def patch(self, request, pk):
        return self._update(request, pk, partial=True)

    def put(self, request, pk):
        return self._update(request, pk, partial=False)

    def _update(self, request, pk, partial):
        bus = self._get_bus(request, pk)
        if isinstance(bus, Response):
            return api_error('You do not have permission to modify this bus.', status_code=403)
        if bus is None:
            return api_error('Bus not found.', status_code=404)
        serializer = BusSerializer(
            bus,
            data=request.data,
            partial=partial,
            context={'operator': bus.operator},
        )
        if not serializer.is_valid():
            return api_error('Bus update failed.', serializer.errors, 400)
        serializer.save()
        return api_success('Bus updated successfully.', {'bus': serializer.data})

    def delete(self, request, pk):
        bus = self._get_bus(request, pk)
        if isinstance(bus, Response):
            return api_error('You do not have permission to delete this bus.', status_code=403)
        if bus is None:
            return api_error('Bus not found.', status_code=404)
        bus.status = Bus.Status.RETIRED
        bus.is_active = False
        bus.save(update_fields=['status', 'is_active', 'updated_at'])
        return api_success('Bus deactivated successfully.', {'bus': BusSerializer(bus).data})


class FleetListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.request.method == 'GET':
            return super().get_permissions()
        return [IsAuthenticated(), IsOperator(), IsApprovedOperator()]

    def get(self, request):
        if request.user.is_admin_role:
            fleets = Fleet.objects.select_related('operator', 'operator__user').prefetch_related('buses')
        elif request.user.is_operator:
            fleets = Fleet.objects.select_related('operator', 'operator__user').prefetch_related('buses').filter(
                operator__user=request.user,
            )
        else:
            fleets = Fleet.objects.none()
        return api_success(
            'Fleets retrieved successfully.',
            {'fleets': FleetSerializer(fleets, many=True).data},
        )

    def post(self, request):
        serializer = FleetSerializer(
            data=request.data,
            context={'operator': request.user.operator_profile},
        )
        if not serializer.is_valid():
            return api_error('Fleet creation failed.', serializer.errors, 400)
        fleet = serializer.save(operator=request.user.operator_profile)
        return api_success(
            'Fleet created successfully.',
            {'fleet': FleetSerializer(fleet).data},
            201,
        )


class FleetDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if (
            self.request.method in ('PATCH', 'PUT', 'DELETE')
            and not getattr(self.request.user, 'is_admin_role', False)
        ):
            return [IsAuthenticated(), IsOperator(), IsApprovedOperator()]
        return super().get_permissions()

    def _get_fleet(self, request, pk):
        fleet = Fleet.objects.select_related('operator', 'operator__user').prefetch_related('buses').filter(pk=pk).first()
        if fleet is None:
            return None
        if request.user.is_admin_role:
            return fleet
        if not request.user.is_operator or fleet.operator.user_id != request.user.id:
            return False
        return fleet

    def get(self, request, pk):
        fleet = self._get_fleet(request, pk)
        if fleet is False:
            return api_error('You do not have permission to access this fleet.', status_code=403)
        if fleet is None:
            return api_error('Fleet not found.', status_code=404)
        return api_success('Fleet retrieved successfully.', {'fleet': FleetSerializer(fleet).data})

    def patch(self, request, pk):
        fleet = self._get_fleet(request, pk)
        if fleet is False:
            return api_error('You do not have permission to modify this fleet.', status_code=403)
        if fleet is None:
            return api_error('Fleet not found.', status_code=404)
        serializer = FleetSerializer(
            fleet,
            data=request.data,
            partial=True,
            context={'operator': fleet.operator},
        )
        if not serializer.is_valid():
            return api_error('Fleet update failed.', serializer.errors, 400)
        fleet = serializer.save()
        return api_success('Fleet updated successfully.', {'fleet': FleetSerializer(fleet).data})

    def delete(self, request, pk):
        fleet = self._get_fleet(request, pk)
        if fleet is False:
            return api_error('You do not have permission to deactivate this fleet.', status_code=403)
        if fleet is None:
            return api_error('Fleet not found.', status_code=404)
        fleet.status = Fleet.Status.INACTIVE
        fleet.is_active = False
        fleet.save(update_fields=['status', 'is_active', 'updated_at'])
        return api_success('Fleet deactivated successfully.', {'fleet': FleetSerializer(fleet).data})


class FleetBusAssignmentAPIView(APIView):
    permission_classes = [IsAuthenticated, IsOperator, IsApprovedOperator]

    def post(self, request, pk):
        fleet = Fleet.objects.filter(pk=pk, operator__user=request.user).first()
        if fleet is None:
            return api_error('Fleet not found or not owned by this operator.', status_code=404)
        bus_id = request.data.get('bus_id')
        if not bus_id:
            return api_error('Bus id is required.', {'bus_id': ['Provide a bus id.']}, 400)
        bus = Bus.objects.filter(pk=bus_id, operator=fleet.operator).first()
        if bus is None:
            return api_error('Bus not found or not owned by this operator.', status_code=404)
        if not bus.is_active or bus.status not in (Bus.Status.ACTIVE,):
            return api_error(
                'Only active buses can be assigned to fleets.',
                {'bus_id': ['Bus is inactive or unavailable.']},
                400,
            )
        fleet.buses.add(bus)
        return api_success('Bus assigned to fleet.', {'fleet': FleetSerializer(fleet).data})

    def delete(self, request, pk):
        fleet = Fleet.objects.filter(pk=pk, operator__user=request.user).first()
        if fleet is None:
            return api_error('Fleet not found or not owned by this operator.', status_code=404)
        bus_id = request.data.get('bus_id')
        if not bus_id:
            return api_error('Bus id is required.', {'bus_id': ['Provide a bus id.']}, 400)
        bus = fleet.buses.filter(pk=bus_id).first()
        if bus is None:
            return api_error('Bus is not assigned to this fleet.', status_code=404)
        fleet.buses.remove(bus)
        return api_success('Bus removed from fleet.', {'fleet': FleetSerializer(fleet).data})
