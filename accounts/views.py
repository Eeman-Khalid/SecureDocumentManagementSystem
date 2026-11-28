
from django.shortcuts import render, redirect
from django.contrib.auth import login

from .forms import RegistrationForm
from .models import UserProfile


def register_view(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()

            UserProfile.objects.create(user=user)

            login(request, user)

            return redirect("dashboard")

    else:
        form = RegistrationForm()

    return render(
        request,
        "registration/register.html",
        {"form": form}
    )


def dashboard_view(request):

    if not request.user.is_authenticated:
        return redirect("login")

    return render(
        request,
        "accounts/dashboard.html"
    )
