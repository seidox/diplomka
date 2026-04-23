from django import forms


class SearchForm(forms.Form):
    check_in = forms.DateField(
        label="Заезд",
        widget=forms.DateInput(
            attrs={
                "type": "text",
                "class": "date-picker",
                "placeholder": "dd.mm.yy",
                "autocomplete": "off",
            }
        ),
    )
    check_out = forms.DateField(
        label="Выезд",
        widget=forms.DateInput(
            attrs={
                "type": "text",
                "class": "date-picker",
                "placeholder": "dd.mm.yy",
                "autocomplete": "off",
            }
        ),
    )
    guests = forms.IntegerField(label="Гостей", min_value=1, max_value=4, initial=1)

    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get("check_in")
        check_out = cleaned_data.get("check_out")
        if check_in and check_out and check_out <= check_in:
            raise forms.ValidationError("Дата выезда должна быть позже даты заезда.")
        return cleaned_data


class BookingForm(forms.Form):
    guest_name = forms.CharField(label="Имя и фамилия", max_length=255)
    email = forms.EmailField(label="E-mail", required=False)
    phone = forms.CharField(label="Телефон", max_length=50)
    comment = forms.CharField(label="Комментарий", widget=forms.Textarea, required=False)
