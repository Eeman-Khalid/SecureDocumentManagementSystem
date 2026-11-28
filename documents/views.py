
import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect

from .forms import DocumentUploadForm
from .models import Document
from .services import (
    encrypt_and_store,
    EncryptionServiceNotConfigured,
)


@login_required
def document_list(request):
    documents = Document.objects.filter(
        owner=request.user
    )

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
