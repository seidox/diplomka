from datetime import date
from decimal import Decimal
from unittest.mock import Mock, patch

from django.test import TestCase, override_settings

from public.models import RoomType

from .adapters import FakePMSAdapter, HttpPMSAdapter, PMSAdapterError


class FakePMSAdapterTests(TestCase):
    def setUp(self):
        self.standard = RoomType.objects.create(
            name="Standard",
            slug="standard",
            max_guests=2,
            is_active=True,
        )
        self.suite = RoomType.objects.create(
            name="Suite",
            slug="suite",
            max_guests=4,
            is_active=True,
        )
        RoomType.objects.create(
            name="Single",
            slug="single",
            max_guests=1,
            is_active=True,
        )
        RoomType.objects.create(
            name="Hidden",
            slug="hidden",
            max_guests=3,
            is_active=False,
        )

    def test_search_available_filters_by_capacity_and_calculates_total_price(self):
        results = FakePMSAdapter().search_available(
            check_in=date(2026, 5, 1),
            check_out=date(2026, 5, 4),
            guests=2,
        )

        self.assertEqual(
            [item["room_type"] for item in results],
            [self.standard, self.suite],
        )
        self.assertEqual(results[0]["price_per_night"], Decimal("20000.00"))
        self.assertEqual(results[0]["total_price"], Decimal("60000.00"))
        self.assertEqual(results[0]["nights"], 3)
        self.assertEqual(results[0]["currency"], "KZT")


@override_settings(PMS_API_BASE_URL="http://pms.test/api/", PMS_TIMEOUT=7)
class HttpPMSAdapterTests(TestCase):
    def setUp(self):
        self.room_type = RoomType.objects.create(
            name="Standard",
            slug="standard",
            max_guests=2,
            is_active=True,
        )

    @patch("pms.adapters.requests.get")
    def test_search_available_maps_known_room_types_and_skips_unknown(
        self, mock_get
    ):
        response = Mock(status_code=200)
        response.json.return_value = {
            "results": [
                {
                    "name": "Standard",
                    "max_capacity": 2,
                    "price_per_night": "24000.00",
                    "total_price": "48000.00",
                    "nights": 2,
                    "currency": "KZT",
                },
                {
                    "name": "Unknown",
                    "max_capacity": 2,
                    "price_per_night": "10000.00",
                    "total_price": "20000.00",
                    "nights": 2,
                    "currency": "KZT",
                },
            ]
        }
        mock_get.return_value = response

        results = HttpPMSAdapter().search_available(
            check_in=date(2026, 5, 1),
            check_out=date(2026, 5, 3),
            guests=2,
        )

        mock_get.assert_called_once_with(
            "http://pms.test/api/availability/",
            params={
                "check_in": "2026-05-01",
                "check_out": "2026-05-03",
                "guests": 2,
            },
            timeout=7,
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["room_type"], self.room_type)
        self.assertEqual(results[0]["slug"], "standard")
        self.assertEqual(results[0]["total_price"], Decimal("48000.00"))

    @patch("pms.adapters.requests.post")
    def test_create_booking_posts_expected_payload(self, mock_post):
        response = Mock(status_code=200)
        response.json.return_value = {"pms_id": 999, "status": "CONFIRMED"}
        mock_post.return_value = response

        result = HttpPMSAdapter().create_booking(
            room_type=self.room_type,
            check_in=date(2026, 5, 1),
            check_out=date(2026, 5, 3),
            guests=2,
            guest_name="Test Guest",
            email="guest@example.com",
            phone="+77010000000",
            comment="Late arrival",
        )

        mock_post.assert_called_once_with(
            "http://pms.test/api/bookings/",
            json={
                "room_type_name": "Standard",
                "check_in": "2026-05-01",
                "check_out": "2026-05-03",
                "guests": 2,
                "guest_name": "Test Guest",
                "email": "guest@example.com",
                "phone": "+77010000000",
                "comment": "Late arrival",
            },
            timeout=7,
        )
        self.assertEqual(result, {"pms_id": 999, "status": "CONFIRMED"})

    @patch("pms.adapters.requests.post", side_effect=Exception("timeout"))
    def test_create_booking_raises_adapter_error_on_request_failure(self, mock_post):
        with self.assertRaises(PMSAdapterError):
            HttpPMSAdapter().create_booking(
                room_type=self.room_type,
                check_in=date(2026, 5, 1),
                check_out=date(2026, 5, 3),
                guests=2,
                guest_name="Test Guest",
                email="guest@example.com",
                phone="+77010000000",
                comment="Late arrival",
            )

        self.assertTrue(mock_post.called)
