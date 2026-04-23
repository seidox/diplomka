from datetime import datetime

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from public.models import RoomType
from pms.adapters import get_pms_adapter

from .forms import BookingForm, SearchForm
from .models import Booking as SiteBooking


def parse_search_params(request):
    form = SearchForm(request.GET or None)
    if form.is_valid():
        return form.cleaned_data, form
    return None, form


def get_room_pricing(adapter, room_type, check_in, check_out, guests):
    results = adapter.search_available(
        check_in=check_in,
        check_out=check_out,
        guests=guests,
    )
    return next((item for item in results if item["room_type"].id == room_type.id), None)


def search(request):
    form = SearchForm(request.GET or None)
    if form.is_valid():
        data = form.cleaned_data
        query = f'?check_in={data["check_in"]}&check_out={data["check_out"]}&guests={data["guests"]}'
        return redirect(reverse("booking:results") + query)
    return render(request, "booking/search.html", {"form": form})


def results(request):
    data, form = parse_search_params(request)
    if not data:
        return render(request, "booking/search.html", {"form": form})

    adapter = get_pms_adapter()
    available = adapter.search_available(
        check_in=data["check_in"],
        check_out=data["check_out"],
        guests=data["guests"],
    )
    return render(request, "booking/results.html", {"form": form, "results": available})


def room_detail(request, slug):
    data, form = parse_search_params(request)
    room_type = get_object_or_404(RoomType, slug=slug, is_active=True)

    pricing = None
    if data:
        adapter = get_pms_adapter()
        pricing = get_room_pricing(
            adapter,
            room_type,
            data["check_in"],
            data["check_out"],
            data["guests"],
        )

    context = {
        "room_type": room_type,
        "form": form,
        "pricing": pricing,
    }
    return render(request, "booking/room_detail.html", context)


def book_room(request, slug):
    room_type = get_object_or_404(RoomType, slug=slug, is_active=True)
    check_in_str = request.GET.get("check_in")
    check_out_str = request.GET.get("check_out")
    guests_str = request.GET.get("guests", "1")

    try:
        check_in = datetime.strptime(check_in_str, "%Y-%m-%d").date()
        check_out = datetime.strptime(check_out_str, "%Y-%m-%d").date()
        guests = int(guests_str)
    except Exception:
        messages.error(request, "Некорректные параметры поиска. Пожалуйста, попробуйте еще раз.")
        return redirect("booking:search")

    adapter = get_pms_adapter()
    try:
        pricing = get_room_pricing(adapter, room_type, check_in, check_out, guests)
    except Exception:
        pricing = None

    if request.method == "POST":
        form = BookingForm(request.POST)
        if form.is_valid():
            if request.user.is_authenticated:
                user = request.user
                full_name = f"{user.first_name} {user.last_name}".strip()
                guest_name = full_name or user.username
                email = user.email or form.cleaned_data.get("email", "")
                phone = getattr(user.profile, "phone", "") or form.cleaned_data.get("phone", "")
            else:
                user = None
                guest_name = form.cleaned_data["guest_name"]
                email = form.cleaned_data["email"]
                phone = form.cleaned_data["phone"]

            comment = form.cleaned_data.get("comment", "")

            try:
                pms_result = adapter.create_booking(
                    room_type=room_type,
                    check_in=check_in,
                    check_out=check_out,
                    guests=guests,
                    guest_name=guest_name,
                    email=email,
                    phone=phone,
                    comment=comment,
                )
            except Exception as exc:
                messages.error(request, f"Не удалось создать бронь в PMS: {exc}")
                return redirect("booking:search")

            pms_status = pms_result.get("status", SiteBooking.Status.CONFIRMED)
            if pms_status not in dict(SiteBooking.Status.choices):
                pms_status = SiteBooking.Status.CONFIRMED

            total_price = pms_result.get("total_price")
            if total_price is None and pricing:
                total_price = pricing["total_price"]

            currency = pms_result.get("currency")
            if currency is None and pricing:
                currency = pricing["currency"]

            site_booking = SiteBooking.objects.create(
                user=user,
                room_type=room_type,
                check_in=check_in,
                check_out=check_out,
                guests=guests,
                guest_name=guest_name,
                email=email,
                phone=phone,
                comment=comment,
                total_price=total_price or 0,
                currency=currency or "KZT",
                pms_id=pms_result.get("pms_id"),
                room_number=pms_result.get("room_number", ""),
                status=pms_status,
            )
            return redirect("booking:confirmation", pk=site_booking.pk)
    else:
        initial = {}
        if request.user.is_authenticated:
            user = request.user
            full_name = f"{user.first_name} {user.last_name}".strip()
            if full_name:
                initial["guest_name"] = full_name
            if user.email:
                initial["email"] = user.email
            phone = getattr(user.profile, "phone", "")
            if phone:
                initial["phone"] = phone
        form = BookingForm(initial=initial)

    context = {
        "room_type": room_type,
        "form": form,
        "check_in": check_in,
        "check_out": check_out,
        "guests": guests,
        "pricing": pricing,
    }
    return render(request, "booking/book_room.html", context)


def booking_confirmation(request, pk):
    booking = get_object_or_404(SiteBooking, pk=pk)
    return render(request, "booking/confirmation.html", {"booking": booking})
