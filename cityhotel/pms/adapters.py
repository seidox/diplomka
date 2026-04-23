import logging
from decimal import Decimal
from typing import Dict, List

import requests
from django.conf import settings

from public.models import RoomType

logger = logging.getLogger(__name__)


class PMSAdapterError(Exception):
    pass


class HttpPMSAdapter:
    def __init__(self):
        base = settings.PMS_API_BASE_URL.rstrip("/")
        self.base_url = f"{base}/"
        self.timeout = getattr(settings, "PMS_TIMEOUT", 5)

    def search_available(self, *, check_in, check_out, guests) -> List[Dict]:
        params = {
            "check_in": check_in.isoformat(),
            "check_out": check_out.isoformat(),
            "guests": guests,
        }

        try:
            response = requests.get(
                self.base_url + "availability/",
                params=params,
                timeout=self.timeout,
            )
        except Exception as exc:
            logger.error("Ошибка подключения к PMS: %s", exc)
            raise PMSAdapterError("PMS недоступна")

        if response.status_code != 200:
            logger.error("Ошибка PMS (%s): %s", response.status_code, response.text)
            raise PMSAdapterError("Ошибка ответа от PMS")

        results = []
        for item in response.json().get("results", []):
            room_type = RoomType.objects.filter(name=item["name"], is_active=True).first()
            if not room_type:
                logger.warning("RoomType с name=%s не найден на сайте", item["name"])
                continue

            results.append(
                {
                    "room_type": room_type,
                    "slug": room_type.slug,
                    "name": room_type.name,
                    "max_capacity": item["max_capacity"],
                    "price_per_night": Decimal(str(item["price_per_night"])),
                    "total_price": Decimal(str(item["total_price"])),
                    "nights": item["nights"],
                    "currency": item["currency"],
                }
            )

        return results

    def create_booking(
        self,
        *,
        room_type,
        check_in,
        check_out,
        guests,
        guest_name,
        email,
        phone,
        comment="",
    ) -> Dict:
        payload = {
            "room_type_name": room_type.name,
            "check_in": check_in.isoformat(),
            "check_out": check_out.isoformat(),
            "guests": guests,
            "guest_name": guest_name,
            "email": email,
            "phone": phone,
            "comment": comment,
        }

        try:
            response = requests.post(
                self.base_url + "bookings/",
                json=payload,
                timeout=self.timeout,
            )
        except Exception as exc:
            logger.error("Ошибка PMS при создании брони: %s", exc)
            raise PMSAdapterError("PMS недоступна")

        if response.status_code != 200:
            logger.error("PMS вернула ошибку (%s): %s", response.status_code, response.text)
            raise PMSAdapterError("Ошибка PMS при создании брони")

        return response.json()


class FakePMSAdapter:
    def search_available(self, *, check_in, check_out, guests):
        nights = (check_out - check_in).days
        room_types = RoomType.objects.filter(is_active=True, max_guests__gte=guests)

        results = []
        for room_type in room_types:
            price = Decimal("20000.00")
            results.append(
                {
                    "room_type": room_type,
                    "slug": room_type.slug,
                    "name": room_type.name,
                    "max_capacity": room_type.max_guests,
                    "price_per_night": price,
                    "total_price": price * nights,
                    "nights": nights,
                    "currency": "KZT",
                }
            )
        return results

    def create_booking(
        self,
        *,
        room_type,
        check_in,
        check_out,
        guests,
        guest_name,
        email,
        phone,
        comment="",
    ):
        return {
            "pms_id": 999,
            "status": "CONFIRMED",
            "total_price": 50000,
        }


def get_pms_adapter():
    if getattr(settings, "PMS_USE_FAKE_ADAPTER", False):
        return FakePMSAdapter()
    return HttpPMSAdapter()
