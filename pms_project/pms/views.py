from decimal import Decimal
from datetime import date, timedelta

from django.db.models import Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.timezone import localdate

from api.views import allocate_room
from .models import Room, Booking, Payment, RoomType
from .forms import BookingForm, PaymentForm, PaymentCreateForm



def calendar_view(request):
    """
    Календарь:
    - по вертикали: комнаты (отсортированы по номеру),
    - по горизонтали: дни,
    - для каждой комнаты+даты своя ячейка,
    - в ячейке может быть бронь с флагами is_start / is_end и balance.
    """
    PERIOD_DAYS = 14

    today = localdate()

    # стартовая дата
    start_param = request.GET.get('start')
    if start_param:
        try:
            start_date = date.fromisoformat(start_param)
        except ValueError:
            start_date = today
    else:
        start_date = today

    days = [start_date + timedelta(days=i) for i in range(PERIOD_DAYS)]
    end_date = days[-1]

    # фильтр по типу номера
    room_type_code = request.GET.get('room_type')
    room_types = RoomType.objects.filter(is_active=True)

    rooms_qs = Room.objects.filter(is_active=True).select_related('room_type')
    if room_type_code:
        rooms_qs = rooms_qs.filter(room_type__code=room_type_code)

    # сортировка по номеру комнаты (201, 202, 203, ...)
    rooms = rooms_qs.order_by('number')

    # брони в этом периоде
    bookings_qs = (
        Booking.objects
        .filter(
            arrival_date__lt=end_date + timedelta(days=1),
            departure_date__gt=start_date,
        )
        .select_related('room', 'guest', 'room_type')
    )

    # предрасчёт оплаченных сумм по каждой броне (без отменённых платежей)
    payments_sum = (
        Payment.objects
        .filter(booking__in=bookings_qs, is_canceled=False)
        .values('booking_id')
        .annotate(paid=Sum('amount'))
    )
    paid_by_booking = {
        row['booking_id']: row['paid'] or Decimal('0')
        for row in payments_sum
    }

    # считаем баланс и цепляем к объектам Booking
    for b in bookings_qs:
        # ПРАВКА: если поле у тебя называется не total_price, а по-другому — поменяй тут
        total = b.total_price
        paid = paid_by_booking.get(b.id, Decimal('0'))
        b.balance = total - paid  # >0 — должен, 0 — ровно, <0 — переплата

    # группируем брони по комнате
    bookings_by_room = {}
    for b in bookings_qs:
        if not b.room_id:
            continue
        bookings_by_room.setdefault(b.room_id, []).append(b)

    room_rows = []
    for room in rooms:
        cells = []
        room_bookings = bookings_by_room.get(room.id, [])
        for d in days:
            active_booking = None
            for b in room_bookings:
                if b.arrival_date <= d < b.departure_date:
                    active_booking = b
                    break

            if active_booking:
                is_start = (d == active_booking.arrival_date)
                is_end = (d == active_booking.departure_date - timedelta(days=1))
            else:
                is_start = False
                is_end = False

            cells.append({
                'date': d,
                'booking': active_booking,
                'is_start': is_start,
                'is_end': is_end,
            })
        room_rows.append({
            'room': room,
            'cells': cells,
        })

    prev_start = start_date - timedelta(days=PERIOD_DAYS)
    next_start = start_date + timedelta(days=PERIOD_DAYS)

    context = {
        'days': days,
        'start_date': start_date,
        'end_date': end_date,
        'today': today,
        'room_rows': room_rows,
        'prev_start': prev_start,
        'next_start': next_start,
        'room_types': room_types,
        'current_room_type': room_type_code,
    }
    return render(request, 'pms/calendar.html', context)

def inhouse_view(request):
    """Проживающие сейчас."""
    today = localdate()
    inhouse = (
        Booking.objects
        .filter(
            status=Booking.Status.CHECKED_IN,
            arrival_date__lte=today,
            departure_date__gt=today,
        )
        .select_related('room', 'guest', 'room_type')
    )

    context = {
        'today': today,
        'bookings': inhouse,
    }
    return render(request, 'pms/inhouse.html', context)


def arrivals_view(request):
    """
    Приезды на выбранную дату (по умолчанию сегодня):
    - фильтр по arrival_date,
    - считаем оплачено и баланс по каждой броне.
    """
    date_param = request.GET.get('date')
    if date_param:
        try:
            target_date = date.fromisoformat(date_param)
        except ValueError:
            target_date = localdate()
    else:
        target_date = localdate()

    bookings = list(
        Booking.objects
        .filter(arrival_date=target_date)
        .select_related('room', 'guest', 'room_type')
        .order_by('room__number', 'guest__last_name')
    )

    if bookings:
        payments_sum = (
            Payment.objects
            .filter(booking__in=bookings, is_canceled=False)
            .values('booking_id')
            .annotate(paid=Sum('amount'))
        )
        paid_by_booking = {
            row['booking_id']: row['paid'] or Decimal('0')
            for row in payments_sum
        }
    else:
        paid_by_booking = {}

    for b in bookings:
        total = b.total_price   # если другое поле — поменяй
        paid = paid_by_booking.get(b.id, Decimal('0'))
        b.paid_amount = paid
        b.balance = total - paid

    return render(request, 'pms/arrivals.html', {
        'bookings': bookings,
        'target_date': target_date,
    })



def departures_view(request):
    """
    Отъезды на выбранную дату (по умолчанию сегодня).
    """
    date_param = request.GET.get('date')
    if date_param:
        try:
            target_date = date.fromisoformat(date_param)
        except ValueError:
            target_date = localdate()
    else:
        target_date = localdate()

    bookings = list(
        Booking.objects
        .filter(departure_date=target_date)
        .select_related('room', 'guest', 'room_type')
        .order_by('room__number', 'guest__last_name')
    )

    if bookings:
        payments_sum = (
            Payment.objects
            .filter(booking__in=bookings, is_canceled=False)
            .values('booking_id')
            .annotate(paid=Sum('amount'))
        )
        paid_by_booking = {
            row['booking_id']: row['paid'] or Decimal('0')
            for row in payments_sum
        }
    else:
        paid_by_booking = {}

    for b in bookings:
        total = b.total_price   # если другое поле — поменяй
        paid = paid_by_booking.get(b.id, Decimal('0'))
        b.paid_amount = paid
        b.balance = total - paid

    return render(request, 'pms/departures.html', {
        'bookings': bookings,
        'target_date': target_date,
    })


def payments_view(request):
    """
    Отчет о платежах:
    - фильтр по дате (период);
    - группировка по способам оплаты;
    - сводные суммы по каждому методу.
    """
    today = localdate()

    start_param = request.GET.get('from')
    end_param = request.GET.get('to')

    if start_param:
        try:
            start_date = date.fromisoformat(start_param)
        except ValueError:
            start_date = today - timedelta(days=30)
    else:
        start_date = today - timedelta(days=30)

    if end_param:
        try:
            end_date = date.fromisoformat(end_param)
        except ValueError:
            end_date = today
    else:
        end_date = today

    payments = (
        Payment.objects
        .filter(
            created_at__date__gte=start_date,
            created_at__date__lte=end_date,
        )
        .select_related('booking', 'booking__room', 'booking__guest')
        .order_by('-created_at')
    )

    # Сводка по методам (для карточек наверху)
    summary = {
        'CASH': Decimal('0'),
        'CARD': Decimal('0'),
        'ONLINE': Decimal('0'),
    }

    # Группировка платежей по методам
    grouped_payments = {
        'CASH': {
            'title': 'Наличные',
            'rows': [],
            'total': Decimal('0'),
        },
        'CARD': {
            'title': 'Картой',
            'rows': [],
            'total': Decimal('0'),
        },
        'ONLINE': {
            'title': 'Онлайн',
            'rows': [],
            'total': Decimal('0'),
        },
    }

    for p in payments:
        method = p.method
        if method not in grouped_payments:
            continue

        # Аннулированные платежи показываем как минус,
        # но в сводке считаем только активные платежи.
        if p.is_canceled:
            amount_effective = -p.amount
        else:
            amount_effective = p.amount
            summary[method] += p.amount

        grouped_payments[method]['rows'].append(p)
        grouped_payments[method]['total'] += amount_effective

    context = {
        'start_date': start_date,
        'end_date': end_date,
        'payments': payments,
        'summary': summary,
        'grouped_payments': grouped_payments,
    }
    return render(request, 'pms/payments.html', context)



def bookings_list_view(request):
    """Список всех бронирований."""
    today = localdate()
    bookings = (
        Booking.objects
        .select_related('room', 'guest', 'room_type')
        .order_by('-created_at')[:100]
    )

    context = {
        'today': today,
        'bookings': bookings,
    }
    return render(request, 'pms/bookings_list.html', context)


def booking_create_view(request):
    """Создание новой брони."""
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            guest = form.get_or_create_guest()
            room_type = data['room_type']
            room = data.get('room')
            arrival = data['arrival_date']
            departure = data['departure_date']
            guests_count = data['guests_count']

            if not room:
                room = allocate_room(room_type, arrival, departure)
                if room is None:
                    form.add_error('room', 'Нет свободных комнат на выбранные даты')
                    return render(request, 'pms/booking_form.html', {'form': form, 'title': 'Р?Р?Р?Р?Рч Р+С?Р?Р?РёС?Р?Р?Р°Р?РёРч'})

            base_price, total_price = form.calculate_price(
                room_type, guests_count, arrival, departure
            )

            Booking.objects.create(
                guest=guest,
                room_type=room_type,
                room=room,
                arrival_date=arrival,
                departure_date=departure,
                guests_count=guests_count,
                base_price=base_price,
                total_price=total_price,
                source=data['source'],
                note=data.get('note', ''),
                status=Booking.Status.CONFIRMED,
            )
            return redirect('pms:bookings_list')
    else:
        form = BookingForm()

    context = {
        'form': form,
        'title': 'Новое бронирование',
    }
    return render(request, 'pms/booking_form.html', context)


def booking_edit_view(request, pk):
    """Редактирование существующей брони."""
    booking = get_object_or_404(Booking, pk=pk)

    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            guest = form.get_or_create_guest()
            room_type = data['room_type']
            room = data.get('room')
            arrival = data['arrival_date']
            departure = data['departure_date']
            guests_count = data['guests_count']

            if not room:
                room = allocate_room(room_type, arrival, departure)
                if room is None:
                    form.add_error('room', 'Нет свободных комнат на выбранные даты')
                    return render(request, 'pms/booking_form.html', {'form': form, 'title': f'Р?Р?Р?Р?Рч #{booking.id}', 'booking': booking})

            base_price, total_price = form.calculate_price(
                room_type, guests_count, arrival, departure
            )

            booking.guest = guest
            booking.room_type = room_type
            booking.room = room
            booking.arrival_date = arrival
            booking.departure_date = departure
            booking.guests_count = guests_count
            booking.base_price = base_price
            booking.total_price = total_price
            booking.source = data['source']
            booking.note = data.get('note', '')
            booking.save()

            return redirect('pms:bookings_list')
    else:
        initial = {
            'first_name': booking.guest.first_name,
            'last_name': booking.guest.last_name,
            'phone': booking.guest.phone,
            'email': booking.guest.email,
            'room_type': booking.room_type,
            'room': booking.room,
            'arrival_date': booking.arrival_date,
            'departure_date': booking.departure_date,
            'guests_count': booking.guests_count,
            'source': booking.source,
            'note': booking.note,
        }
        form = BookingForm(initial=initial)

    context = {
        'form': form,
        'title': f'Бронь #{booking.id}',
        'booking': booking,
    }
    return render(request, 'pms/booking_form.html', context)


def booking_checkin_view(request, pk):
    """Заселение (check-in)."""
    booking = get_object_or_404(Booking, pk=pk)
    if booking.status in [Booking.Status.BOOKED, Booking.Status.CONFIRMED]:
        booking.status = Booking.Status.CHECKED_IN
        booking.save()
    return redirect('pms:bookings_list')


def booking_checkout_view(request, pk):
    """Выезд (check-out)."""
    booking = get_object_or_404(Booking, pk=pk)
    if booking.status == Booking.Status.CHECKED_IN:
        booking.status = Booking.Status.CHECKED_OUT
        booking.save()
    return redirect('pms:bookings_list')


def booking_cancel_view(request, pk):
    """Отмена брони."""
    booking = get_object_or_404(Booking, pk=pk)
    if booking.status not in [Booking.Status.CHECKED_OUT, Booking.Status.CANCELLED]:
        booking.status = Booking.Status.CANCELLED
        booking.save()
    return redirect('pms:bookings_list')


def booking_detail_view(request, pk):
    """
    Детали одного бронирования:
    - информация по гостю, номеру, датам;
    - список всех платежей (включая аннулированные);
    - оплачено / баланс по активным платежам.
    """
    booking = get_object_or_404(Booking, pk=pk)

    # все платежи по брони (для истории в таблице)
    payments = booking.payments.all().order_by('-created_at')

    # считаем оплачено только по не аннулированным платежам
    paid_amount = booking.payments.filter(is_canceled=False).aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0')

    total = booking.total_price
    balance = total - paid_amount

    context = {
        'booking': booking,
        'payments': payments,
        'paid_amount': paid_amount,
        'balance': balance,
    }
    return render(request, 'pms/booking_detail.html', context)



    

def payment_cancel_view(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    booking_id = payment.booking_id
    payment.is_canceled = True
    payment.save()
    return redirect('pms:booking_detail', pk=booking_id)


def payment_edit_view(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    booking = payment.booking
    if request.method == 'POST':
        form = PaymentForm(request.POST, instance=payment)
        if form.is_valid():
            form.save()
            return redirect('pms:booking_detail', pk=booking.id)
    else:
        form = PaymentForm(instance=payment)
    return render(request, 'pms/payment_edit.html', {'form': form, 'payment': payment, 'booking': booking})


def payment_create_view(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)

    if request.method == "POST":
        form = PaymentCreateForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.booking = booking
            payment.save()
            return redirect('pms:booking_detail', pk=booking_id)
    else:
        form = PaymentCreateForm()

    return render(request, 'pms/payment_create.html', {
        'form': form,
        'booking': booking,
    })

