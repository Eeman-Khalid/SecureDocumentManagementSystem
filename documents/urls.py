
from django.urls import path
from . import views

app_name = "documents"

urlpatterns = [
    path(
        "",
        views.document_list,
        name="list"
    ),
    path(
        "upload/",
        views.upload_document,
        name="upload"
    ),
    path(
        "<uuid:document_id>/download/",
        views.download_document,
        name="download"
    ),
    path(
        "<uuid:document_id>/edit/",
        views.edit_document,
        name="edit"
    ),
    path(
        "<uuid:document_id>/delete/",
        views.delete_document,
        name="delete"
    ),
]
