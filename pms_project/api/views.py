from datetime import datetime
import json
from decimal import Decimal

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404

from pms.models import RoomType, RoomRate, Guest, Booking, Room
from django.db.models import Q


@require_GET
def availability(request):
    """
    API: доступные типы номеров по датам.
    Учитывает реальные брони и количество комнат.
    """
    try:
        check_in_str = request.GET['check_in']
        check_out_str = request.GET['check_out']
        guests = int(request.GET.get('guests', 1))

        check_in = datetime.fromisoformat(check_in_str).date()
        check_out = datetime.fromisoformat(check_out_str).date()
    except Exception:
        return JsonResponse({'error': 'Invalid parameters'}, status=400)

    nights = (check_out - check_in).days
    if nights <= 0:
        return JsonResponse({'error': 'Invalid date range'}, status=400)

    room_types = RoomType.objects.filter(
        is_active=True,
        max_capacity__gte=guests
    )

    results = []

    for rt in room_types:
        # количество активных комнат данного типа
        total_rooms = Room.objects.filter(room_type=rt, is_active=True).count()
        if total_rooms == 0:
            continue

        # брони, пересекающиеся с нашим диапазоном (заезд/выезд)
        overlapping_bookings = Booking.objects.filter(
            room_type=rt,
            status__in=[
                Booking.Status.BOOKED,
                Booking.Status.CONFIRMED,
                Booking.Status.CHECKED_IN,
            ],
        ).filter(
            arrival_date__lt=check_out,
            departure_date__gt=check_in,
        ).count()

        # если все комнаты заняты – не показываем этот тип
        if overlapping_bookings >= total_rooms:
            continue

        # тариф под нужное количество гостей
        rate = RoomRate.objects.filter(
            room_type=rt,
            guests_count=guests,
            is_active=True
        ).first()

        if not rate:
            continue

        item = {
            "name": rt.name,
            "max_capacity": rt.max_capacity,
            "price_per_night": float(rate.price),
            "total_price": float(rate.price * nights),
            "nights": nights,
            "currency": rate.currency,
        }
        results.append(item)

    return JsonResponse({"results": results})

def allocate_room(room_type, arrival_date, departure_date):
    """
    Выбирает свободную комнату данного типа на указанный период.
    Приоритет:
      1) комнаты, где последняя цифра номера — нечётная
      2) если их нет — комнаты с чётной последней цифрой
    Если цифр в номере нет — считаем как чётный/в конец списка.
    """
    # все активные комнаты этого типа
    rooms_qs = Room.objects.filter(room_type=room_type, is_active=True).order_by('number')

    active_statuses = [
        Booking.Status.BOOKED,
        Booking.Status.CONFIRMED,
        Booking.Status.CHECKED_IN,
    ]

    odd_available = []
    even_available = []

    for room in rooms_qs:
        # Проверяем, есть ли пересекающиеся брони по этой комнате
        has_overlap = Booking.objects.filter(
            room=room,
            status__in=active_statuses,
            arrival_date__lt=departure_date,
            departure_date__gt=arrival_date,
        ).exists()

        if has_overlap:
            continue

        # Ищем последнюю цифру в номере (с конца строки)
        last_digit = None
        for ch in reversed(room.number.strip()):
            if ch.isdigit():
                last_digit = int(ch)
                break

        # Если цифр нет — кидаем в even_available (во вторую очередь)
        if last_digit is None:
            even_available.append(room)
        elif last_digit % 2 == 1:
            odd_available.append(room)
        else:
            even_available.append(room)

    if odd_available:
        return odd_available[0]
    if even_available:
        return even_available[0]
    return None

@csrf_exempt
@require_POST
def create_booking(request):
    """
    Создание брони из сайта отеля.
    Ожидаем JSON вида:
    {
        "room_type_name": "Комфорт",
        "check_in": "2025-12-06",
        "check_out": "2025-12-07",
        "guests": 2,
        "guest_name": "...",
        "email": "...",
        "phone": "...",
        "comment": "..."
    }
    """
    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    try:
        room_type_name = data["room_type_name"]
        check_in = datetime.fromisoformat(data["check_in"]).date()
        check_out = datetime.fromisoformat(data["check_out"]).date()
        guests = int(data.get("guests", 1))
    except Exception:
        return JsonResponse({"error": "Invalid parameters"}, status=400)

    if (check_out - check_in).days <= 0:
        return JsonResponse({"error": "Invalid date range"}, status=400)

    room_type = RoomType.objects.filter(name=room_type_name, is_active=True).first()
    if not room_type:
        return JsonResponse({"error": "Unknown room type"}, status=400)

    # логика выбора конкретной комнаты
    room = allocate_room(room_type, check_in, check_out)
    if room is None:
        return JsonResponse({"error": "No free rooms for this type on selected dates"}, status=409)

    # гость
    guest_name = data.get("guest_name", "").strip()
    email = data.get("email", "").strip()
    phone = data.get("phone", "").strip()
    comment = data.get("comment", "").strip()

    guest = Guest.objects.create(
        first_name=guest_name,
        last_name="",
        email=email,
        phone=phone,
        comment=comment,
    )

    # тариф
    rate = RoomRate.objects.filter(
        room_type=room_type,
        guests_count=guests,
        is_active=True
    ).first()

    if not rate:
        return JsonResponse({"error": "No rate for this guests count"}, status=400)

    nights = (check_out - check_in).days
    base_price = rate.price
    total_price = rate.price * nights

    booking = Booking.objects.create(
        room_type=room_type,
        room=room,                     # ← ВАЖНО: привязали конкретный номер
        guest=guest,
        arrival_date=check_in,
        departure_date=check_out,
        guests_count=guests,
        base_price=base_price,
        total_price=total_price,
        status=Booking.Status.CONFIRMED,
        source=Booking.Source.WEB,
        note=comment,
    )

    return JsonResponse({
        "pms_id": booking.id,
        "status": booking.status,
        "room_number": room.number,
        "room_type": room_type.name,
        "check_in": str(check_in),
        "check_out": str(check_out),
        "guests": guests,
        "total_price": float(total_price),
        "currency": rate.currency,
    })

