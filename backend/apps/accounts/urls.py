from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CustomerRegisterView,
    DemoAreaView,
    LogoutView,
    MeView,
    OperatorApproveView,
    OperatorDeactivateView,
    OperatorDetailView,
    OperatorListView,
    OperatorPendingListView,
    OperatorRejectView,
    OperatorRegisterView,
    OperatorMeView,
    UserListView,
    UserDetailView,
    EmailTokenView,
)

urlpatterns = [
    path('register/', CustomerRegisterView.as_view(), name='register'),
    path('operator/register/', OperatorRegisterView.as_view(), name='operator-register'),
    path('login/', EmailTokenView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('me/', MeView.as_view(), name='me'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('demo/', DemoAreaView.as_view(), name='demo-area'),
    path('users/', UserListView.as_view(), name='user-list'),
    path('users/<int:pk>/', UserDetailView.as_view(), name='user-detail'),
    path('operators/', OperatorListView.as_view(), name='operator-list'),
    path('operators/pending/', OperatorPendingListView.as_view(), name='operator-pending'),
    path('operators/me/', OperatorMeView.as_view(), name='operator-me'),
    path('operators/<int:pk>/', OperatorDetailView.as_view(), name='operator-detail'),
    path('operators/<int:pk>/approve/', OperatorApproveView.as_view(), name='operator-approve'),
    path('operators/<int:pk>/reject/', OperatorRejectView.as_view(), name='operator-reject'),
    path('operators/<int:pk>/activation/', OperatorDeactivateView.as_view(), name='operator-activation'),
]
