from rest_framework import serializers
from django.contrib.auth.models import User
from .models import MeetingRoom, Booking, Equipment, Notification


class EquipmentSerializer(serializers.ModelSerializer):
    """Сериализатор для оборудования"""

    class Meta:
        model = Equipment
        fields = ['id', 'name', 'icon']


class MeetingRoomSerializer(serializers.ModelSerializer):
    equipment = EquipmentSerializer(many=True, read_only=True)
    equipment_ids = serializers.PrimaryKeyRelatedField(
        queryset=Equipment.objects.all(),
        many=True,
        write_only=True,
        source='equipment',
        required=False
    )

    class Meta:
        model = MeetingRoom
        fields = ['id', 'name', 'capacity', 'description', 'image',
                  'equipment', 'equipment_ids', 'location', 'is_active',
                  'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class BookingSerializer(serializers.ModelSerializer):
    """Сериализатор для бронирований"""
    room_name = serializers.ReadOnlyField(source='room.name')
    room_capacity = serializers.ReadOnlyField(source='room.capacity')
    user_name = serializers.ReadOnlyField(source='user.username')
    user_email = serializers.ReadOnlyField(source='user.email')

    class Meta:
        model = Booking
        fields = [
            'id', 'room', 'room_name', 'room_capacity', 'user', 'user_name',
            'user_email', 'title', 'description', 'date', 'start_time',
            'end_time', 'attendees_count', 'status', 'notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']


class BookingCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания бронирования (с валидацией)"""

    class Meta:
        model = Booking
        fields = [
            'room', 'title', 'description', 'date', 'start_time',
            'end_time', 'attendees_count', 'notes'
        ]

    def validate(self, data):
        """Проверка на конфликт бронирований и длительности"""
        # Проверяем, что время начала меньше времени окончания
        if data['start_time'] >= data['end_time']:
            raise serializers.ValidationError({
                'end_time': 'Время окончания должно быть позже времени начала'
            })

        # Проверяем длительность бронирования (должна быть 2 часа)
        from datetime import datetime, timedelta
        start = datetime.combine(data['date'], data['start_time'])
        end = datetime.combine(data['date'], data['end_time'])
        duration = (end - start).seconds / 3600

        if duration != 2:
            raise serializers.ValidationError({
                'end_time': 'Бронирование должно быть на 2 часа'
            })

        # Проверяем, что количество участников не превышает вместимость комнаты
        if data['attendees_count'] > data['room'].capacity:
            raise serializers.ValidationError({
                'attendees_count': f'Количество участников не может превышать {data["room"].capacity}'
            })

        # Проверяем на существующие бронирования
        conflicting = Booking.objects.filter(
            room=data['room'],
            date=data['date'],
            status__in=['pending', 'approved'],
            start_time__lt=data['end_time'],
            end_time__gt=data['start_time']
        ).exists()

        if conflicting:
            raise serializers.ValidationError({
                'room': 'На это время уже есть бронирование в данной комнате'
            })

        return data

    def validate(self, data):
        """Проверка на конфликт бронирований и длительности"""
        # Проверяем, что время начала меньше времени окончания
        if data['start_time'] >= data['end_time']:
            raise serializers.ValidationError({
                'end_time': 'Время окончания должно быть позже времени начала'
            })

        # Проверяем длительность бронирования (должна быть 2 часа)
        from datetime import datetime
        start = datetime.combine(data['date'], data['start_time'])
        end = datetime.combine(data['date'], data['end_time'])
        duration = (end - start).seconds / 3600

        if duration != 2:
            raise serializers.ValidationError({
                'end_time': 'Бронирование должно быть на 2 часа'
            })

        # Проверяем, что количество участников не превышает вместимость комнаты
        if data['attendees_count'] > data['room'].capacity:
            raise serializers.ValidationError({
                'attendees_count': f'Количество участников не может превышать {data["room"].capacity}'
            })

        # Проверяем на существующие бронирования
        conflicting = Booking.objects.filter(
            room=data['room'],
            date=data['date'],
            status__in=['pending', 'approved'],
            start_time__lt=data['end_time'],
            end_time__gt=data['start_time']
        ).exists()

        if conflicting:
            raise serializers.ValidationError({
                'room': 'На это время уже есть бронирование в данной комнате'
            })

        return data


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор для пользователей"""

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'is_staff']


class NotificationSerializer(serializers.ModelSerializer):
    """Сериализатор для уведомлений"""

    class Meta:
        model = Notification
        fields = ['id', 'type', 'title', 'message', 'is_read', 'link', 'created_at']
        read_only_fields = ['created_at']


class BookingListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка бронирований (краткая информация)"""
    room_name = serializers.ReadOnlyField(source='room.name')

    class Meta:
        model = Booking
        fields = [
            'id', 'title', 'room_name', 'date', 'start_time', 'end_time', 'status'
        ]