from django.db import models
from django.utils.text import slugify


class RoomType(models.Model):
    BED_CHOICES = [
        ("twin", "Twin"),
        ("double", "Double"),
        ("king", "King"),
    ]

    name = models.CharField(max_length=100, verbose_name="Название")
    slug = models.SlugField(
        max_length=120,
        unique=True,
        verbose_name="Слаг (для URL)",
        help_text="Можно оставить пустым — заполняется автоматически.",
    )
    short_description = models.CharField(
        max_length=255,
        verbose_name="Краткое описание",
        blank=True,
    )
    description = models.TextField(verbose_name="Полное описание", blank=True)
    area_sqm = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name="Площадь (м²)",
        null=True,
        blank=True,
    )
    max_guests = models.PositiveIntegerField(default=2, verbose_name="Максимум гостей")
    bed_type = models.CharField(
        max_length=10,
        choices=BED_CHOICES,
        default="double",
        verbose_name="Тип кровати",
    )
    has_balcony = models.BooleanField(default=False, verbose_name="Балкон")
    has_city_view = models.BooleanField(default=False, verbose_name="Вид на город")
    has_workspace = models.BooleanField(default=True, verbose_name="Рабочее место")
    has_air_conditioning = models.BooleanField(default=True, verbose_name="Кондиционер")
    family_friendly = models.BooleanField(default=False, verbose_name="Подходит для семьи")
    main_image = models.ImageField(upload_to="rooms/", blank=True, null=True, verbose_name="Основное фото")
    sort_order = models.PositiveIntegerField(default=0, verbose_name="Порядок сортировки")
    is_active = models.BooleanField(default=True, verbose_name="Показывать на сайте")

    class Meta:
        verbose_name = "Тип номера"
        verbose_name_plural = "Типы номеров"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Hall(models.Model):
    name = models.CharField(max_length=120, verbose_name="Название зала")
    slug = models.SlugField(
        max_length=140,
        unique=True,
        verbose_name="Слаг (для URL)",
        help_text="Можно оставить пустым — заполняется автоматически.",
    )
    short_description = models.CharField(
        max_length=255,
        verbose_name="Краткое описание",
        blank=True,
    )
    description = models.TextField(verbose_name="Полное описание", blank=True)
    capacity_theatre = models.PositiveIntegerField(null=True, blank=True, verbose_name="Вместимость (театр)")
    capacity_classroom = models.PositiveIntegerField(null=True, blank=True, verbose_name="Вместимость (класс)")
    capacity_u_shape = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Вместимость (П-образная)",
    )
    has_projector = models.BooleanField(default=True, verbose_name="Проектор")
    has_sound_system = models.BooleanField(default=True, verbose_name="Звуковая система")
    has_natural_light = models.BooleanField(default=False, verbose_name="Естественный свет")
    main_image = models.ImageField(upload_to="halls/", blank=True, null=True, verbose_name="Основное фото")
    sort_order = models.PositiveIntegerField(default=0, verbose_name="Порядок сортировки")
    is_active = models.BooleanField(default=True, verbose_name="Показывать на сайте")

    class Meta:
        verbose_name = "Зал"
        verbose_name_plural = "Залы"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
