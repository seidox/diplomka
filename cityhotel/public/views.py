from django.shortcuts import get_object_or_404, render

from .models import Hall, RoomType


def home(request):
    all_room_types = list(RoomType.objects.filter(is_active=True))
    room_types = []
    priority = [
        ("standard", "standart", "стандарт"),
        ("deluxe", "delux", "делюкс"),
        ("lux", "люкс"),
    ]

    for variants in priority:
        for room in all_room_types:
            haystack = f"{room.slug} {room.name}".lower()
            if any(variant in haystack for variant in variants) and room not in room_types:
                room_types.append(room)
                break

    for room in all_room_types:
        if len(room_types) >= 3:
            break
        haystack = f"{room.slug} {room.name}".lower()
        if "econom" in haystack or "эконом" in haystack:
            continue
        if room not in room_types:
            room_types.append(room)

    context = {
        "room_types": room_types,
        "halls": Hall.objects.filter(is_active=True)[:2],
    }
    return render(request, "public/home.html", context)


def hotel(request):
    return render(request, "public/hotel.html")


def rooms(request):
    room_types = list(RoomType.objects.filter(is_active=True))
    priority = {
        "эконом": 0,
        "econom": 0,
        "стандарт": 1,
        "standard": 1,
        "standart": 1,
        "комфорт": 2,
        "comfort": 2,
        "делюкс": 3,
        "deluxe": 3,
        "delux": 3,
        "люкс": 4,
        "lux": 4,
        "suite": 4,
    }

    def room_rank(room):
        haystack = f"{room.slug} {room.name}".lower()
        for key, rank in priority.items():
            if key in haystack:
                return rank
        return 999

    room_types.sort(key=room_rank)
    return render(request, "public/rooms.html", {"room_types": room_types})


def halls(request):
    return render(request, "public/halls.html", {"halls": Hall.objects.filter(is_active=True)})


def gallery(request):
    context = {
        "room_types": RoomType.objects.filter(is_active=True),
        "halls": Hall.objects.filter(is_active=True),
    }
    return render(request, "public/gallery.html", context)


def contacts(request):
    return render(request, "public/contacts.html")


def room_detail(request, slug):
    room = get_object_or_404(RoomType, slug=slug, is_active=True)
    return render(request, "public/room_detail.html", {"room": room})
