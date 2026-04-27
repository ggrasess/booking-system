from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('rooms', views.MeetingRoomViewSet)
router.register('bookings', views.BookingViewSet)
router.register('equipment', views.EquipmentViewSet)
router.register('notifications', views.NotificationViewSet, basename='notification')
router.register('users', views.UserViewSet)

urlpatterns = [
    path('', include(router.urls)),

    # Эндпоинты авторизации
    path('auth/login/', views.CustomAuthToken.as_view(), name='api_login'),
    path('auth/register/', views.register_user, name='api_register'),
    path('auth/user/', views.get_user_info, name='api_user_info'),
]