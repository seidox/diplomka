from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from booking.models import Booking
from public.models import RoomType

from .models import Profile

User = get_user_model()


class AccountsViewsTests(TestCase):
    def setUp(self):
        self.room_type = RoomType.objects.create(
            name="Standard",
            slug="standard",
            max_guests=2,
            is_active=True,
        )

    @patch("accounts.views._send_confirmation_email")
    def test_register_creates_guest_profile_and_logs_user_in(self, mock_send_confirmation):
        response = self.client.post(
            reverse("accounts:register"),
            data={
                "username": "guest1",
                "first_name": "Test",
                "last_name": "Guest",
                "email": "guest@example.com",
                "phone": "+77010000000",
                "password1": "StrongPassword123",
                "password2": "StrongPassword123",
            },
        )

        user = User.objects.get(username="guest1")

        self.assertRedirects(response, reverse("accounts:profile"))
        self.assertEqual(user.profile.role, Profile.Roles.GUEST)
        self.assertEqual(user.profile.phone, "+77010000000")
        self.assertEqual(self.client.session.get("_auth_user_id"), str(user.pk))
        mock_send_confirmation.assert_called_once_with(user)

    def test_profile_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_confirm_email_marks_profile_as_confirmed(self):
        user = User.objects.create_user(
            username="guest2",
            password="StrongPassword123",
            email="guest2@example.com",
        )
        user.profile.email_confirm_code = "abc123"
        user.profile.save(update_fields=["email_confirm_code"])

        response = self.client.get(reverse("accounts:confirm_email", args=["abc123"]))

        user.profile.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertTrue(user.profile.email_confirmed)
        self.assertEqual(user.profile.email_confirm_code, "")

    def test_admin_bookings_denies_guest_user(self):
        user = User.objects.create_user(username="guest3", password="StrongPassword123")
        self.client.force_login(user)

        response = self.client.get(reverse("accounts:admin_bookings"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_admin_bookings_renders_for_admin(self):
        admin = User.objects.create_user(username="admin1", password="StrongPassword123")
        admin.profile.role = Profile.Roles.ADMIN
        admin.profile.save(update_fields=["role"])
        Booking.objects.create(
            room_type=self.room_type,
            check_in="2026-05-01",
            check_out="2026-05-03",
            guests=2,
            guest_name="Admin Guest",
            email="guest@example.com",
            phone="+77010000000",
            total_price="48000.00",
            currency="KZT",
        )

        self.client.force_login(admin)
        response = self.client.get(reverse("accounts:admin_bookings"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admin Guest")
