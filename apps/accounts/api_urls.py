"""API URL routing for BusTripAlert accounts module."""

from django.urls import path

from apps.accounts import api_views

app_name = 'accounts_api'

urlpatterns = [
    path('register/', api_views.RegisterAPIView.as_view(), name='register'),
    path('login/', api_views.LoginAPIView.as_view(), name='login'),
    path('logout/', api_views.LogoutAPIView.as_view(), name='logout'),
    path('profile/', api_views.ProfileAPIView.as_view(), name='profile'),
    path('profile/update/', api_views.ProfileUpdateAPIView.as_view(), name='profile_update'),
    path('change-password/', api_views.ChangePasswordAPIView.as_view(), name='change_password'),
    path('admin/users/', api_views.AdminUserDirectoryAPIView.as_view(), name='admin_users'),
]
