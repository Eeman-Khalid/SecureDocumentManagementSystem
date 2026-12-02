from django.urls import path
from . import views

app_name = "audit"

urlpatterns = [
    path(
        "security-activity/",
        views.security_activity_view,
        name="security_activity"
    ),
]
