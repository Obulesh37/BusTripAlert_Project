"""Bus API routes."""

from django.urls import path

from apps.buses.api_views import (
    BusDetailAPIView,
    BusListCreateAPIView,
    FleetBusAssignmentAPIView,
    FleetDetailAPIView,
    FleetListCreateAPIView,
)

app_name = 'buses'

urlpatterns = [
    path('', BusListCreateAPIView.as_view(), name='bus_list'),
    path('fleets/', FleetListCreateAPIView.as_view(), name='fleet_list'),
    path('fleets/<int:pk>/', FleetDetailAPIView.as_view(), name='fleet_detail'),
    path('fleets/<int:pk>/buses/', FleetBusAssignmentAPIView.as_view(), name='fleet_buses'),
    path('<int:pk>/', BusDetailAPIView.as_view(), name='bus_detail'),
]
