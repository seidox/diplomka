import secrets

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView, PasswordResetView
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone

from booking.models import Booking as SiteBooking

from .forms import GuestRegistrationForm
from .models import Profile


def _send_confirmation_email(user):
    profile = user.profile
    code = secrets.token_hex(3)
    profile.email_confirm_code = code
    profile.email_confirm_sent_at = timezone.now()
    profile.save(update_fields=["email_confirm_code", "email_confirm_sent_at"])

    if user.email:
        send_mail(
            "Подтверждение email",
            f"Ваш код подтверждения: {code}",
            getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@example.com"),
            [user.email],
            fail_silently=False,
        )


class UserLoginView(LoginView):
    template_name = "accounts/login.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["google_enabled"] = getattr(settings, "ENABLE_ALLAUTH", False)
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.request.user
        if hasattr(user, "profile") and not user.profile.email_confirmed:
            _send_confirmation_email(user)
            messages.info(
                self.request,
                "Email не подтвержден. Мы отправили новый код подтверждения на почту.",
            )
        return response


class CustomPasswordResetView(PasswordResetView):
    template_name = "accounts/password_reset_form.html"
    email_template_name = "accounts/password_reset_email.html"
    success_url = reverse_lazy("accounts:password_reset_done")
    subject_template_name = "accounts/password_reset_subject.txt"

    def form_valid(self, form):
        messages.info(self.request, "Если такой email найден, письмо со ссылкой отправлено.")
        return super().form_valid(form)


def register(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    if request.method == "POST":
        form = GuestRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            _send_confirmation_email(user)
            login(request, user)
            messages.success(request, "Аккаунт создан. Проверьте почту и подтвердите email.")
            return redirect("accounts:profile")
    else:
        form = GuestRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


@login_required
def resend_confirmation(request):
    _send_confirmation_email(request.user)
    messages.info(request, "Новый код отправлен на ваш email.")
    return redirect("accounts:profile")


def confirm_email(request, code):
    profile = Profile.objects.filter(email_confirm_code=code).select_related("user").first()
    if not profile:
        messages.error(request, "Неверный или устаревший код подтверждения.")
        return redirect("accounts:login")

    profile.email_confirmed = True
    profile.email_confirm_code = ""
    profile.save(update_fields=["email_confirmed", "email_confirm_code"])
    messages.success(request, "Email успешно подтвержден.")
    return redirect("accounts:profile")


@login_required
def profile(request):
    role = getattr(request.user.profile, "role", Profile.Roles.GUEST)
    bookings = []
    if role == Profile.Roles.GUEST:
        bookings = SiteBooking.objects.filter(user=request.user).order_by("-check_in")
    return render(request, "accounts/profile.html", {"bookings": bookings, "role": role})


def is_admin(user):
    return user.is_authenticated and getattr(user.profile, "role", None) == Profile.Roles.ADMIN


@user_passes_test(is_admin)
def admin_bookings(request):
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")

    bookings = SiteBooking.objects.select_related("room_type", "user").order_by("-check_in")
    if date_from:
        bookings = bookings.filter(check_in__gte=date_from)
    if date_to:
        bookings = bookings.filter(check_out__lte=date_to)

    context = {
        "bookings": bookings,
        "date_from": date_from,
        "date_to": date_to,
    }
    return render(request, "accounts/admin_bookings.html", context)


@login_required
def my_bookings(request):
    bookings = SiteBooking.objects.filter(user=request.user).order_by("-id")
    return render(request, "accounts/my_bookings.html", {"bookings": bookings})


def logout_view(request):
    logout(request)
    return redirect("public:home")
