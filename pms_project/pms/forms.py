from django import forms
from .models import Booking, Guest, Room, RoomRate, Payment



class BookingForm(forms.Form):
    first_name = forms.CharField(label='Имя', max_length=100)
    last_name = forms.CharField(label='Фамилия', max_length=100, required=False)
    phone = forms.CharField(label='Телефон', max_length=50, required=False)
    email = forms.EmailField(label='Email', required=False)

    room_type = forms.ModelChoiceField(label='Тип номера', queryset=None)
    room = forms.ModelChoiceField(label='Комната', queryset=None, required=False)

    arrival_date = forms.DateField(label='Дата заезда', widget=forms.DateInput(attrs={'type': 'date'}))
    departure_date = forms.DateField(label='Дата выезда', widget=forms.DateInput(attrs={'type': 'date'}))
    guests_count = forms.IntegerField(label='Гостей', min_value=1)

    source = forms.ChoiceField(
        label='Источник',
        choices=Booking.Source.choices,
        initial=Booking.Source.PHONE,
    )
    note = forms.CharField(label='Комментарий', widget=forms.Textarea, required=False)

    def __init__(self, *args, **kwargs):
        room_type_qs = kwargs.pop('room_type_qs', None)
        room_qs = kwargs.pop('room_qs', None)
        super().__init__(*args, **kwargs)

        from .models import RoomType  # импорт здесь, чтобы избежать циклов
        self.fields['room_type'].queryset = room_type_qs or RoomType.objects.filter(is_active=True)
        self.fields['room'].queryset = room_qs or Room.objects.filter(is_active=True)

    def clean(self):
        cleaned = super().clean()
        room = cleaned.get('room')
        arrival = cleaned.get('arrival_date')
        departure = cleaned.get('departure_date')

        if arrival and departure and arrival >= departure:
            raise forms.ValidationError('Дата выезда должна быть позже даты заезда.')

        # простая проверка пересечений по комнате
        if room and arrival and departure:
            qs = Booking.objects.filter(
                room=room,
                arrival_date__lt=departure,
                departure_date__gt=arrival,
            )
            # при редактировании можно будет исключить текущую бронь — здесь пока базовый вариант
            if qs.exists():
                raise forms.ValidationError('На эти даты эта комната уже занята.')

        return cleaned

    def get_or_create_guest(self):
        data = self.cleaned_data
        guest, created = Guest.objects.get_or_create(
            first_name=data['first_name'],
            last_name=data.get('last_name', ''),
            phone=data.get('phone', ''),
            email=data.get('email', ''),
        )
        return guest

    def calculate_price(self, room_type, guests_count, arrival_date, departure_date):
        nights = (departure_date - arrival_date).days
        try:
            rate = RoomRate.objects.get(
                room_type=room_type,
                guests_count=guests_count,
                is_active=True
            )
            base_price = rate.price
            total_price = base_price * nights
        except RoomRate.DoesNotExist:
            base_price = 0
            total_price = 0
        return base_price, total_price

class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['amount', 'method', 'comment']
        labels = {
            'amount': 'Сумма',
            'method': 'Способ оплаты',
            'comment': 'Комментарий',
        }
        widgets = {
            'amount': forms.NumberInput(attrs={
                'class': 'input-text',
                'step': '0.01',
                'placeholder': 'Введите сумму',
            }),
            'method': forms.Select(attrs={
                'class': 'input-select',
            }),
            'comment': forms.TextInput(attrs={
                'class': 'input-text',
                'placeholder': 'Комментарий к платежу',
            }),
        }

class PaymentCreateForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['method', 'amount']
        widgets = {
            'method': forms.Select(attrs={
                'class': 'input-select',
            }),
            'amount': forms.NumberInput(attrs={
                'class': 'input-text',
                'step': '0.01',
                'placeholder': 'Введите сумму',
            }),
        }
