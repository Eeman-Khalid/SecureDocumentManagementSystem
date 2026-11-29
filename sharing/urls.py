from django.urls import path
from . import views

app_name = "sharing"

urlpatterns = [
    path(
        "shared/",
        views.shared_documents,
        name="shared"
    ),

    path(
        "<uuid:document_id>/share/",
        views.share_document,
        name="share"
    ),

    path(
        "<int:share_id>/revoke/",
        views.revoke_share,
        name="revoke"
    ),
]