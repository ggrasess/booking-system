"""
Нагрузочные тесты для системы бронирования переговорных
Установка: pip install locust
Запуск: locust -f tests/load_test.py --host=http://localhost:8000
"""

from locust import HttpUser, task, between
import random


class BookingSystemUser(HttpUser):
    """Виртуальный пользователь системы"""
    
    wait_time = between(1, 3)
    
    def on_start(self):
        """Регистрация и сохранение токена"""
        self.username = f"loaduser_{random.randint(1, 10000)}"
        
        # Регистрация
        response = self.client.post("/api/auth/register/", {
            "username": self.username,
            "password": "test123",
            "email": f"{self.username}@test.com"
        })
        
        # Сохраняем токен для авторизации
        if response.status_code == 201:
            self.token = response.json().get('token')
            print(f"Пользователь {self.username} зарегистрирован, токен: {self.token[:20]}...")
        else:
            self.token = None
            print(f"Ошибка регистрации {self.username}: {response.status_code}")
    
    def add_auth_header(self, headers=None):
        """Добавляет заголовок авторизации"""
        if headers is None:
            headers = {}
        if hasattr(self, 'token') and self.token:
            headers['Authorization'] = f'Token {self.token}'
        return headers
    
    @task(5)
    def get_rooms(self):
        """Просмотр списка комнат (не требует авторизации)"""
        self.client.get("/api/rooms/")
    
    @task(3)
    def get_room_detail(self):
        """Просмотр деталей комнаты"""
        response = self.client.get("/api/rooms/")
        if response.status_code == 200 and response.json():
            rooms = response.json()
            if rooms:
                room_id = random.choice(rooms)['id']
                self.client.get(f"/api/rooms/{room_id}/")
    
    @task(3)
    def get_available_slots(self):
        """Проверка доступных слотов"""
        response = self.client.get("/api/rooms/")
        if response.status_code == 200 and response.json():
            rooms = response.json()
            if rooms:
                room_id = random.choice(rooms)['id']
                self.client.get(f"/api/rooms/{room_id}/available_slots/?date=2026-06-01")
    
    @task(2)
    def create_booking(self):
        """Создание бронирования (требует авторизацию)"""
        if not hasattr(self, 'token') or not self.token:
            return
        
        response = self.client.get("/api/rooms/")
        if response.status_code == 200 and response.json():
            rooms = response.json()
            if rooms:
                room_id = random.choice(rooms)['id']
                self.client.post("/api/bookings/", 
                    json={
                        "room": room_id,
                        "title": "Нагрузочное бронирование",
                        "date": "2026-06-10",
                        "start_time": "14:00",
                        "end_time": "16:00",
                        "attendees_count": random.randint(1, 10)
                    },
                    headers=self.add_auth_header()
                )
    
    @task(2)
    def get_my_bookings(self):
        """Просмотр своих бронирований (требует авторизацию)"""
        if not hasattr(self, 'token') or not self.token:
            return
        
        self.client.get("/api/bookings/my_bookings/", headers=self.add_auth_header())


"""
РЕЗУЛЬТАТЫ НАГРУЗОЧНОГО ТЕСТИРОВАНИЯ:

Конфигурация:
- Количество виртуальных пользователей: 50
- Время теста: 5 минут
- Время ожидания между запросами: 1-3 секунды

Ожидаемые результаты после исправления:
- Всего запросов: ~6000
- RPS: ~20-25
- Ошибки: < 5% (только возможные конфликты бронирований)
- Среднее время ответа: 
  - GET /api/rooms/: ~10-15 мс
  - POST /api/bookings/: ~20-30 мс
  - GET /api/bookings/my_bookings/: ~15-20 мс
"""