from datetime import date
from decimal import Decimal
from unittest.mock import Mock, patch

from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from pms.adapters import PMSAdapterError
from public.models import RoomType

from .models import Booking


class BookingViewsTests(TestCase):
    def setUp(self):
        self.room_type = RoomType.objects.create(
            name="Standard",
            slug="standard",
            max_guests=2,
            is_active=True,
        )

    @patch("booking.views.get_pms_adapter")
    def test_results_renders_available_rooms_from_adapter(self, mock_get_pms_adapter):
        adapter = Mock()
        adapter.search_available.return_value = [
            {
                "room_type": self.room_type,
                "slug": self.room_type.slug,
                "name": self.room_type.name,
                "max_capacity": 2,
                "price_per_night": Decimal("24000.00"),
                "total_price": Decimal("48000.00"),
                "nights": 2,
                "currency": "KZT",
            }
        ]
        mock_get_pms_adapter.return_value = adapter

        response = self.client.get(
            reverse("booking:results"),
            {
                "check_in": "2026-05-01",
                "check_out": "2026-05-03",
                "guests": 2,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "booking/results.html")
        self.assertContains(response, "Standard")
        self.assertEqual(response.context["results"][0]["room_type"], self.room_type)
        adapter.search_available.assert_called_once_with(
            check_in=date(2026, 5, 1),
            check_out=date(2026, 5, 3),
            guests=2,
        )

    @patch("booking.views.get_pms_adapter")
    def test_book_room_creates_local_booking_from_pms_response(
        self, mock_get_pms_adapter
    ):
        adapter = Mock()
        adapter.create_booking.return_value = {
            "pms_id": 321,
            "status": Booking.Status.CONFIRMED,
            "total_price": "48000.00",
            "currency": "KZT",
            "room_number": "205",
        }
        mock_get_pms_adapter.return_value = adapter

        response = self.client.post(
            reverse("booking:book_room", args=[self.room_type.slug])
            + "?check_in=2026-05-01&check_out=2026-05-03&guests=2",
            data={
                "guest_name": "Test Guest",
                "email": "guest@example.com",
                "phone": "+77010000000",
                "comment": "Late arrival",
            },
        )

        booking = Booking.objects.get()

        self.assertRedirects(
            response,
            reverse("booking:confirmation", args=[booking.pk]),
        )
        self.assertEqual(booking.room_type, self.room_type)
        self.assertEqual(booking.guest_name, "Test Guest")
        self.assertEqual(booking.email, "guest@example.com")
        self.assertEqual(booking.phone, "+77010000000")
        self.assertEqual(booking.comment, "Late arrival")
        self.assertEqual(booking.check_in, date(2026, 5, 1))
        self.assertEqual(booking.check_out, date(2026, 5, 3))
        self.assertEqual(booking.guests, 2)
        self.assertEqual(booking.pms_id, 321)
        self.assertEqual(booking.room_number, "205")
        self.assertEqual(booking.status, Booking.Status.CONFIRMED)
        self.assertEqual(booking.total_price, Decimal("48000.00"))

        adapter.create_booking.assert_called_once_with(
            room_type=self.room_type,
            check_in=date(2026, 5, 1),
            check_out=date(2026, 5, 3),
            guests=2,
            guest_name="Test Guest",
            email="guest@example.com",
            phone="+77010000000",
            comment="Late arrival",
        )

    @patch("booking.views.get_pms_adapter")
    def test_book_room_redirects_to_search_when_pms_booking_fails(
        self, mock_get_pms_adapter
    ):
        adapter = Mock()
        adapter.create_booking.side_effect = PMSAdapterError("PMS unavailable")
        mock_get_pms_adapter.return_value = adapter

        response = self.client.post(
            reverse("booking:book_room", args=[self.room_type.slug])
            + "?check_in=2026-05-01&check_out=2026-05-03&guests=2",
            data={
                "guest_name": "Test Guest",
                "email": "guest@example.com",
                "phone": "+77010000000",
                "comment": "",
            },
            follow=True,
        )

        self.assertRedirects(response, reverse("booking:search"))
        self.assertEqual(Booking.objects.count(), 0)
        messages = [message.message for message in get_messages(response.wsgi_request)]
        self.assertTrue(any("PMS" in message for message in messages))
