
import os
import uuid
from types import SimpleNamespace

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_POST

from audit.services import record_audit_event
from sharing.permissions import can_view_document, can_edit_document

from .forms import DocumentUploadForm, DocumentReplaceForm
from .models import Document
from .services import (
    encrypt_and_store,
    decrypt_document,
    delete_encrypted_file,
    EncryptionServiceNotConfigured,
    DocumentIntegrityError,
    DocumentStorageError,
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

            try:
                metadata = encrypt_and_store(
                    uploaded_file,
                    document.storage_key
                )

                document.content_type = metadata["content_type"]
                document.file_size = metadata["file_size"]
                document.save()

                record_audit_event(
                    actor=request.user,
                    event_type="DOCUMENT_UPLOADED",
                    details={
                        "title": document.title,
                        "filename": document.original_filename
                    },
                    target_document_id=document.id
                )

                messages.success(
                    request,
                    "Document encrypted and uploaded securely."
                )

                return redirect("documents:list")

            except EncryptionServiceNotConfigured as error:
                messages.error(request, str(error))

            except OSError:
                messages.error(
                    request,
                    "Unable to store the encrypted document."
                )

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
        id=document_id
    )

    if not can_view_document(request.user, document):
        return HttpResponse(status=404)

    try:
        decrypted_content = decrypt_document(document)

        record_audit_event(
            actor=request.user,
            event_type="DOCUMENT_DOWNLOADED",
            details={
                "title": document.title,
                "filename": document.original_filename
            },
            target_document_id=document.id
        )

        response = HttpResponse(
            decrypted_content,
            content_type=document.content_type or "application/octet-stream"
        )

        response["Content-Disposition"] = content_disposition_header(
            as_attachment=True,
            filename=document.original_filename
        )

        return response

    except DocumentIntegrityError:
        messages.error(
            request,
            "Document integrity verification failed."
        )

    except (DocumentStorageError, EncryptionServiceNotConfigured) as error:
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

        record_audit_event(
            actor=request.user,
            event_type="DOCUMENT_DELETED",
            details={
                "title": document.title,
                "filename": document.original_filename
            },
            target_document_id=document.id
        )

        document.delete()

        messages.success(
            request,
            "Document deleted successfully."
        )

    except DocumentStorageError as error:
        messages.error(request, str(error))

    return redirect("documents:list")


@login_required
def edit_document(request, document_id):
    document = get_object_or_404(
        Document,
        id=document_id
    )

    if not can_edit_document(request.user, document):
        return HttpResponse(status=404)

    if request.method == "POST":
        form = DocumentReplaceForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():
            uploaded_file = form.cleaned_data["file"]

            old_document = SimpleNamespace(
                storage_key=document.storage_key
            )

            new_storage_key = uuid.uuid4()

            try:
                metadata = encrypt_and_store(
                    uploaded_file,
                    new_storage_key
                )

                document.storage_key = new_storage_key
                document.original_filename = os.path.basename(
                    uploaded_file.name
                )
                document.content_type = metadata["content_type"]
                document.file_size = metadata["file_size"]

                document.save(
                    update_fields=[
                        "storage_key",
                        "original_filename",
                        "content_type",
                        "file_size",
                        "updated_at"
                    ]
                )

                record_audit_event(
                    actor=request.user,
                    event_type="DOCUMENT_MODIFIED",
                    details={
                        "title": document.title,
                        "filename": document.original_filename
                    },
                    target_document_id=document.id
                )

                try:
                    delete_encrypted_file(old_document)
                except DocumentStorageError:
                    messages.warning(
                        request,
                        "Document replaced, but old encrypted files "
                        "could not be cleaned up."
                    )
                else:
                    messages.success(
                        request,
                        "Document replaced and encrypted successfully."
                    )

                return redirect("documents:list")

            except EncryptionServiceNotConfigured as error:
                messages.error(request, str(error))

            except (DocumentStorageError, OSError):
                messages.error(
                    request,
                    "Unable to replace the encrypted document."
                )

    else:
        form = DocumentReplaceForm()

    return render(
        request,
        "documents/edit.html",
        {
            "form": form,
            "document": document
        }
    )
