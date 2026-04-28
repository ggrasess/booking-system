from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from datetime import date, time, timedelta
from .models import MeetingRoom, Equipment, Booking


class MeetingRoomModelTest(TestCase):
    """Тесты модели переговорных комнат"""

    def setUp(self):
        self.room = MeetingRoom.objects.create(
            name="Тестовая комната",
            capacity=10,
            description="Комната для тестирования"
        )

    def test_room_creation(self):
        """Тест создания комнаты"""
        self.assertEqual(self.room.name, "Тестовая комната")
        self.assertEqual(self.room.capacity, 10)
        self.assertTrue(self.room.is_active)

    def test_room_str_method(self):
        """Тест строкового представления"""
        expected = "Тестовая комната (10 мест)"
        self.assertEqual(str(self.room), expected)


class BookingModelTest(TestCase):
    """Тесты модели бронирований"""

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="testpass123"
        )
        self.room = MeetingRoom.objects.create(
            name="Тестовая комната",
            capacity=10
        )
        self.booking = Booking.objects.create(
            room=self.room,
            user=self.user,
            title="Тестовое бронирование",
            date=date.today() + timedelta(days=1),
            start_time=time(10, 0),
            end_time=time(12, 0),
            attendees_count=5
        )

    def test_booking_creation(self):
        """Тест создания бронирования"""
        self.assertEqual(self.booking.title, "Тестовое бронирование")
        self.assertEqual(self.booking.status, "pending")

    def test_booking_status_approved(self):
        """Тест статуса подтверждено"""
        self.booking.status = "approved"
        self.booking.save()
        self.assertEqual(self.booking.status, "approved")

    def test_booking_status_rejected(self):
        """Тест статуса отклонено"""
        self.booking.status = "rejected"
        self.booking.save()
        self.assertEqual(self.booking.status, "rejected")


class RoomAPITest(TestCase):
    """Тесты API комнат"""

    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser(
            username="admin",
            password="admin123",
            email="admin@test.com"
        )
        self.room = MeetingRoom.objects.create(
            name="API Тест комната",
            capacity=15
        )

    def test_get_rooms_list(self):
        """Тест получения списка комнат"""
        response = self.client.get('/api/rooms/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_room_as_admin(self):
        """Тест создания комнаты администратором"""
        self.client.force_authenticate(user=self.admin)
        data = {
            "name": "Новая комната",
            "capacity": 20,
            "description": "Тестовая комната"
        }
        response = self.client.post('/api/rooms/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_delete_room_as_admin(self):
        """Тест удаления комнаты администратором"""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(f'/api/rooms/{self.room.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class BookingAPITest(TestCase):
    """Тесты API бронирований"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="testuser",
            password="testpass123"
        )
        self.room = MeetingRoom.objects.create(
            name="Тест комната",
            capacity=10
        )

    def test_create_booking_requires_auth(self):
        """Тест: создание бронирования требует авторизации"""
        data = {
            "room": self.room.id,
            "title": "Тест",
            "date": "2026-05-01",
            "start_time": "10:00",
            "end_time": "12:00",
            "attendees_count": 5
        }
        response = self.client.post('/api/bookings/', data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_booking_authenticated(self):
        """Тест: создание бронирования авторизованным пользователем"""
        self.client.force_authenticate(user=self.user)
        data = {
            "room": self.room.id,
            "title": "Тестовое бронирование",
            "date": "2026-05-01",
            "start_time": "10:00",
            "end_time": "12:00",
            "attendees_count": 5
        }
        response = self.client.post('/api/bookings/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_booking_conflict(self):
        """Тест: нельзя создать пересекающееся бронирование"""
        self.client.force_authenticate(user=self.user)

        # Первое бронирование
        booking1 = {
            "room": self.room.id,
            "title": "Первое",
            "date": "2026-05-01",
            "start_time": "10:00",
            "end_time": "12:00",
            "attendees_count": 5
        }
        self.client.post('/api/bookings/', booking1)

        # Второе бронирование (пересекается)
        booking2 = {
            "room": self.room.id,
            "title": "Второе",
            "date": "2026-05-01",
            "start_time": "11:00",
            "end_time": "13:00",
            "attendees_count": 5
        }
        response = self.client.post('/api/bookings/', booking2)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class AuthAPITest(TestCase):
    """Тесты авторизации"""

    def setUp(self):
        self.client = APIClient()

    def test_user_registration(self):
        """Тест регистрации пользователя"""
        data = {
            "username": "newuser",
            "password": "newpass123",
            "email": "new@test.com"
        }
        response = self.client.post('/api/auth/register/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)

    def test_user_login(self):
        """Тест входа пользователя"""
        User.objects.create_user(username="testuser", password="testpass123")
        data = {
            "username": "testuser",
            "password": "testpass123"
        }
        response = self.client.post('/api/auth/login/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)