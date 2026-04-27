from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class Equipment(models.Model):
    """Оборудование для переговорных комнат"""
    name = models.CharField(max_length=100, verbose_name="Название")
    icon = models.CharField(max_length=50, blank=True, verbose_name="Иконка")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Оборудование"
        verbose_name_plural = "Оборудование"


class MeetingRoom(models.Model):
    """Модель переговорной комнаты"""
    name = models.CharField(max_length=100, verbose_name="Название")
    capacity = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        verbose_name="Вместимость (человек)"
    )
    description = models.TextField(blank=True, verbose_name="Описание")
    image = models.ImageField(upload_to='rooms/', null=True, blank=True, verbose_name="Фото")
    equipment = models.ManyToManyField(Equipment, blank=True, verbose_name="Оборудование")
    location = models.CharField(max_length=200, blank=True, verbose_name="Расположение")
    is_active = models.BooleanField(default=True, verbose_name="Активна")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    def __str__(self):
        return f"{self.name} ({self.capacity} мест)"

    class Meta:
        ordering = ['name']
        verbose_name = "Переговорная комната"
        verbose_name_plural = "Переговорные комнаты"


class Booking(models.Model):
    """Модель бронирования"""
    STATUS_CHOICES = [
        ('pending', 'Ожидает подтверждения'),
        ('approved', 'Подтверждено'),
        ('rejected', 'Отклонено'),
        ('cancelled', 'Отменено'),
        ('completed', 'Завершено'),
    ]

    room = models.ForeignKey(MeetingRoom, on_delete=models.CASCADE, related_name='bookings', verbose_name="Комната")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings', verbose_name="Пользователь")

    title = models.CharField(max_length=200, verbose_name="Название мероприятия")
    description = models.TextField(blank=True, verbose_name="Описание")

    date = models.DateField(verbose_name="Дата")
    start_time = models.TimeField(verbose_name="Время начала")
    end_time = models.TimeField(verbose_name="Время окончания")

    attendees_count = models.IntegerField(default=1, validators=[MinValueValidator(1)],
                                          verbose_name="Количество участников")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Статус")

    # Для интеграции с календарями
    calendar_event_id = models.CharField(max_length=255, blank=True, verbose_name="ID события в календаре")
    calendar_type = models.CharField(max_length=50, blank=True, choices=[('google', 'Google'), ('outlook', 'Outlook')],
                                     verbose_name="Тип календаря")

    notes = models.TextField(blank=True, verbose_name="Примечания")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    def __str__(self):
        return f"{self.room.name} - {self.date} {self.start_time} ({self.user.username})"

    class Meta:
        ordering = ['date', 'start_time']
        unique_together = ['room', 'date', 'start_time']  # Защита от двойного бронирования
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"


class Notification(models.Model):
    """Уведомления для пользователей"""
    TYPE_CHOICES = [
        ('booking_created', 'Бронирование создано'),
        ('booking_approved', 'Бронирование подтверждено'),
        ('booking_rejected', 'Бронирование отклонено'),
        ('booking_reminder', 'Напоминание о бронировании'),
        ('system', 'Системное уведомление'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.title}"

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Уведомление"
        verbose_name_plural = "Уведомления"