from django.test import TestCase
from django.urls import reverse

from .models import Hall, RoomType


class PublicPagesTests(TestCase):
    def setUp(self):
        self.room = RoomType.objects.create(
            name="Standard",
            slug="standard",
            short_description="Уютный номер",
            max_guests=2,
            is_active=True,
        )
        self.hall = Hall.objects.create(
            name="Conference Hall",
            slug="conference-hall",
            short_description="Просторный зал",
            is_active=True,
        )

    def test_home_page_renders(self):
        response = self.client.get(reverse("public:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "City Hotel")

    def test_rooms_page_lists_active_rooms(self):
        response = self.client.get(reverse("public:rooms"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.room.name)

    def test_room_detail_page_renders_for_active_room(self):
        response = self.client.get(reverse("public:room_detail", args=[self.room.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.room.name)

    def test_halls_page_lists_active_halls(self):
        response = self.client.get(reverse("public:halls"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.hall.name)
