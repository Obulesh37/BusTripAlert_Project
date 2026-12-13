"""Root URL configuration for BusTripAlert.

Includes core authentication/dashboard routes and clean integration mount points
for future feature modules.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from config.views import HealthCheckAPIView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.accounts.urls')),

    # API version 1
    path('api/v1/health/', HealthCheckAPIView.as_view(), name='api_v1_health'),
    path('api/v1/accounts/', include('apps.accounts.api_urls')),
    path('api/v1/operators/', include('apps.operators.api_urls')),
    path('api/v1/demo/', include('apps.demo.api_urls')),

    # Backward-compatible health alias
    path('api/health/', HealthCheckAPIView.as_view(), name='api_health'),
<<<<<<< HEAD
    path('api/accounts/', include('apps.accounts.api_urls', namespace='accounts_api')),
    path('api/operators/', include('apps.operators.api_urls', namespace='operators_api')),
    path('api/demo/', include('apps.demo.api_urls', namespace='demo_api')),
    path('api/v1/health/', HealthCheckAPIView.as_view(), name='api_v1_health'),
    path('api/v1/', include('config.api_urls')),
=======
>>>>>>> 4d128c013753f069421e9c4e7e621b7796ae9171

    # Modular app routes
    path('passengers/', include('apps.passengers.urls')),
    path('operators/', include('apps.operators.urls')),
    path('buses/', include('apps.buses.urls')),
    path('routes/', include('apps.routes.urls')),
    path('bookings/', include('apps.bookings.urls')),
    path('tracking/', include('apps.tracking.urls')),
    path('notifications/', include('apps.notifications.urls')),
    path('payments/', include('apps.payments.urls')),
    path('support/', include('apps.support.urls')),
    path('admin-panel/', include('apps.admin_panel.urls')),
    path('demo/', include('apps.demo.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
