from django.db import models


class RoomType(models.Model):
    class Codes(models.TextChoices):
        ECONOM = 'ECONOM', 'Эконом'
        STANDARD = 'STANDARD', 'Стандарт'
        COMFORT = 'COMFORT', 'Комфорт'
        HANDICAP = 'HANDICAP', 'Хендикап'
        DELUXE = 'DELUXE', 'Делюкс'
        LUX = 'LUX', 'Люкс'

    code = models.CharField(max_length=20, choices=Codes.choices, unique=True)
    name = models.CharField(max_length=100)
    max_capacity = models.PositiveIntegerField(default=2)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Room(models.Model):
    number = models.CharField(max_length=10, unique=True)
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name='rooms')
    floor = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f'{self.number} ({self.room_type.code})'


class RoomRate(models.Model):
    room_type = models.ForeignKey(RoomType, on_delete=models.CASCADE, related_name='rates')
    guests_count = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='KZT')
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('room_type', 'guests_count')

    def __str__(self):
        return f'{self.room_type.code} - {self.guests_count} гость(ей): {self.price} {self.currency}'


class Guest(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    document_number = models.CharField(max_length=100, blank=True)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        name = f'{self.first_name} {self.last_name}'.strip()
        if self.phone:
            return f'{name} ({self.phone})'
        return name


class Booking(models.Model):
    class Status(models.TextChoices):
        BOOKED = 'BOOKED', 'Забронировано'
        CONFIRMED = 'CONFIRMED', 'Подтверждено'
        CHECKED_IN = 'CHECKED_IN', 'Проживает'
        CHECKED_OUT = 'CHECKED_OUT', 'Выехал'
        NO_SHOW = 'NO_SHOW', 'Не заехал'
        CANCELLED = 'CANCELLED', 'Отменено'

    class Source(models.TextChoices):
        WEB = 'WEB', 'Сайт'
        PHONE = 'PHONE', 'Телефон'
        WALK_IN = 'WALK_IN', 'Живой гость'

    external_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text='ID бронирования во внешней PMS/системе'
    )

    room = models.ForeignKey(
        Room,
        on_delete=models.PROTECT,
        related_name='bookings',
        null=True,
        blank=True,
        help_text='Конкретный номер, если уже назначен'
    )

    room_type = models.ForeignKey(
        RoomType,
        on_delete=models.PROTECT,
        related_name='bookings'
    )

    guest = models.ForeignKey(
        Guest,
        on_delete=models.PROTECT,
        related_name='bookings'
    )

    arrival_date = models.DateField()
    departure_date = models.DateField()

    guests_count = models.PositiveIntegerField(default=1)

    base_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,            # Цена за ночь
    )

    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,            # Цена за всё пребывание
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMED,
    )

    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.WEB,
    )

    note = models.TextField(
        blank=True,
        help_text='Комментарий администратора'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'#{self.id} {self.guest} {self.arrival_date}–{self.departure_date}'


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = 'CASH', 'Наличные'
        CARD = 'CARD', 'Карта'
        ONLINE = 'ONLINE', 'Онлайн'

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    method = models.CharField(
        max_length=10,
        choices=Method.choices
    )

    created_at = models.DateTimeField(auto_now_add=True)
    comment = models.CharField(max_length=255, blank=True)
    is_canceled = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.amount} {self.get_method_display()} (бронь #{self.booking_id})'
