from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.db.models import Q
from datetime import datetime, date
from .models import MeetingRoom, Booking, Equipment, Notification
from .serializers import (
    MeetingRoomSerializer, BookingSerializer, BookingCreateSerializer,
    UserSerializer, EquipmentSerializer, NotificationSerializer, BookingListSerializer
)


class MeetingRoomViewSet(viewsets.ModelViewSet):
    queryset = MeetingRoom.objects.filter(is_active=True)
    serializer_class = MeetingRoomSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [AllowAny()]

    @action(detail=True, methods=['get'])
    def available_slots(self, request, pk=None):
        """Получение свободных временных слотов для комнаты (слоты по 2 часа)"""
        room = self.get_object()
        date_str = request.query_params.get('date')

        if not date_str:
            return Response(
                {'error': 'Необходимо указать дату (format: YYYY-MM-DD)'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Получаем уже забронированные слоты
        booked_slots = Booking.objects.filter(
            room=room,
            date=date_str,
            status__in=['pending', 'approved']
        ).values('start_time', 'end_time')

        # Генерируем доступные слоты (по 2 часа с 9:00 до 19:00)
        available_slots = []
        start_hour = 9
        end_hour = 19  # Заканчиваем в 19:00
        slot_duration = 2  # 2 часа

        for hour in range(start_hour, end_hour, slot_duration):
            slot_start = f"{hour:02d}:00"
            slot_end = f"{hour + slot_duration:02d}:00"

            # Проверяем, не занят ли слот
            is_booked = False
            for booked in booked_slots:
                booked_start = str(booked['start_time'])[:5]
                booked_end = str(booked['end_time'])[:5]
                if not (slot_end <= booked_start or slot_start >= booked_end):
                    is_booked = True
                    break

            if not is_booked:
                available_slots.append({
                    'start': slot_start,
                    'end': slot_end
                })

        return Response({
            'room_id': room.id,
            'room_name': room.name,
            'date': date_str,
            'slot_duration': '2 часа',
            'available_slots': available_slots
        })

    @action(detail=True, methods=['get'])
    def bookings(self, request, pk=None):
        room = self.get_object()
        bookings = room.bookings.filter(status__in=['pending', 'approved'])

        date_str = request.query_params.get('date')
        if date_str:
            bookings = bookings.filter(date=date_str)

        serializer = BookingListSerializer(bookings, many=True)
        return Response(serializer.data)


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Booking.objects.all()
        return Booking.objects.filter(user=user)

    def get_serializer_class(self):
        if self.action == 'create':
            return BookingCreateSerializer
        return BookingSerializer

    def perform_create(self, serializer):
        booking = serializer.save(user=self.request.user)

        Notification.objects.create(
            user=self.request.user,
            type='booking_created',
            title='Бронирование создано',
            message=f'Ваше бронирование "{booking.title}" создано и ожидает подтверждения',
            link=f'/bookings/{booking.id}/'
        )

        for admin in User.objects.filter(is_staff=True):
            Notification.objects.create(
                user=admin,
                type='booking_created',
                title='Новое бронирование',
                message=f'Пользователь {self.request.user.username} создал бронирование "{booking.title}"',
                link=f'/admin/api/booking/{booking.id}/change/'
            )

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        booking = self.get_object()

        if not request.user.is_staff:
            return Response(
                {'error': 'Нет прав для подтверждения бронирования'},
                status=status.HTTP_403_FORBIDDEN
            )

        booking.status = 'approved'
        booking.save()

        Notification.objects.create(
            user=booking.user,
            type='booking_approved',
            title='Бронирование подтверждено',
            message=f'Ваше бронирование "{booking.title}" подтверждено!',
            link=f'/bookings/{booking.id}/'
        )

        return Response({'status': 'approved', 'message': 'Бронирование подтверждено'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        booking = self.get_object()

        if not request.user.is_staff:
            return Response(
                {'error': 'Нет прав для отклонения бронирования'},
                status=status.HTTP_403_FORBIDDEN
            )

        reason = request.data.get('reason', 'Не указана')
        booking.status = 'rejected'
        booking.save()

        Notification.objects.create(
            user=booking.user,
            type='booking_rejected',
            title='Бронирование отклонено',
            message=f'Ваше бронирование "{booking.title}" отклонено. Причина: {reason}',
            link=f'/bookings/{booking.id}/'
        )

        return Response({'status': 'rejected', 'message': 'Бронирование отклонено'})

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        booking = self.get_object()

        if booking.user != request.user and not request.user.is_staff:
            return Response(
                {'error': 'Нельзя отменить чужое бронирование'},
                status=status.HTTP_403_FORBIDDEN
            )

        booking.status = 'cancelled'
        booking.save()

        Notification.objects.create(
            user=booking.user,
            type='booking_rejected',
            title='Бронирование отменено',
            message=f'Ваше бронирование "{booking.title}" отменено',
            link=f'/bookings/{booking.id}/'
        )

        return Response({'status': 'cancelled', 'message': 'Бронирование отменено'})

    @action(detail=False, methods=['get'])
    def my_bookings(self, request):
        bookings = Booking.objects.filter(user=request.user)

        status_filter = request.query_params.get('status')
        if status_filter:
            bookings = bookings.filter(status=status_filter)

        date_filter = request.query_params.get('date_filter')
        today = date.today()

        if date_filter == 'upcoming':
            bookings = bookings.filter(date__gte=today)
        elif date_filter == 'past':
            bookings = bookings.filter(date__lt=today)

        serializer = BookingListSerializer(bookings, many=True)
        return Response(serializer.data)


class EquipmentViewSet(viewsets.ModelViewSet):
    queryset = Equipment.objects.all()
    serializer_class = EquipmentSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        queryset = Equipment.objects.all()
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(name__icontains=search)
        return queryset


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Notification.objects.none()
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return Notification.objects.filter(user=self.request.user)
        return Notification.objects.none()

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response({'status': 'marked_as_read'})

    @action(detail=False, methods=['post'])
    def mark_all_as_read(self, request):
        self.get_queryset().update(is_read=True)
        return Response({'status': 'all_marked_as_read'})


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]


# ========== АВТОРИЗАЦИЯ ==========

class CustomAuthToken(ObtainAuthToken):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data,
                                           context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, created = Token.objects.get_or_create(user=user)

        return Response({
            'token': token.key,
            'user': UserSerializer(user).data
        })


@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    username = request.data.get('username')
    password = request.data.get('password')
    email = request.data.get('email', '')

    if not username or not password:
        return Response({'error': 'Username и password обязательны'},
                        status=status.HTTP_400_BAD_REQUEST)

    if User.objects.filter(username=username).exists():
        return Response({'error': 'Пользователь с таким именем уже существует'},
                        status=status.HTTP_400_BAD_REQUEST)

    user = User.objects.create_user(
        username=username,
        password=password,
        email=email
    )

    token, created = Token.objects.get_or_create(user=user)

    return Response({
        'token': token.key,
        'user': UserSerializer(user).data
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_info(request):
    serializer = UserSerializer(request.user)
    return Response(serializer.data)