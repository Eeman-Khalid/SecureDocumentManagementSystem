
import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_POST

from .forms import DocumentUploadForm
from .models import Document
from .services import (
    encrypt_and_store,
    decrypt_document,
    delete_encrypted_file,
    EncryptionServiceNotConfigured,
)


@login_required
def document_list(request):
    documents = Document.objects.filter(owner=request.user)

    return render(
        request,
        "documents/document_list.html",
        {"documents": documents}
    )


@login_required
def upload_document(request):
    if request.method == "POST":
        form = DocumentUploadForm(request.POST, request.FILES)

        if form.is_valid():
            uploaded_file = form.cleaned_data["file"]

            document = form.save(commit=False)
            document.owner = request.user
            document.original_filename = os.path.basename(
                uploaded_file.name
            )
            document.content_type = uploaded_file.content_type or ""
            document.file_size = uploaded_file.size

            try:
                encrypt_and_store(
                    uploaded_file,
                    document.storage_key
                )

                document.save()

                messages.success(
                    request,
                    "Document uploaded securely."
                )
                return redirect("documents:list")

            except EncryptionServiceNotConfigured as error:
                messages.error(request, str(error))

    else:
        form = DocumentUploadForm()

    return render(
        request,
        "documents/upload.html",
        {"form": form}
    )


@login_required
def download_document(request, document_id):
    document = get_object_or_404(
        Document,
        id=document_id,
        owner=request.user
    )

    try:
        decrypted_content = decrypt_document(document)

        response = HttpResponse(
            decrypted_content,
            content_type=document.content_type or "application/octet-stream"
        )

        response["Content-Disposition"] = content_disposition_header(
            True,
            document.original_filename
        )

        return response

    except EncryptionServiceNotConfigured as error:
        messages.error(request, str(error))
        return redirect("documents:list")


@login_required
@require_POST
def delete_document(request, document_id):
    document = get_object_or_404(
        Document,
        id=document_id,
        owner=request.user
    )

    try:
        delete_encrypted_file(document)
        document.delete()

        messages.success(request, "Document deleted successfully.")

    except EncryptionServiceNotConfigured as error:
        messages.error(request, str(error))

    return redirect("documents:list")
