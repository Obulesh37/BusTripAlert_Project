from django.contrib import admin

from apps.buses.models import Bus, Fleet


@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ('registration_number', 'name', 'operator', 'route', 'bus_type', 'total_seats', 'status', 'is_active')
    list_filter = ('bus_type', 'status', 'is_active')
    search_fields = ('registration_number', 'name', 'operator__company_name')


@admin.register(Fleet)
class FleetAdmin(admin.ModelAdmin):
    list_display = ('name', 'operator', 'status', 'is_active', 'created_at')
    list_filter = ('status', 'is_active')
    search_fields = ('name', 'operator__company_name')
    filter_horizontal = ('buses',)
