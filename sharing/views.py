
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)
from django.views.decorators.http import require_POST

from audit.services import record_audit_event
from documents.models import Document

from .models import DocumentShare
from .forms import DocumentShareForm


@login_required
def share_document(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id,
        owner=request.user
    )

    if request.method == "POST":

        form = DocumentShareForm(request.POST)

        if form.is_valid():

            recipient = form.cleaned_data["recipient"]
            permission = form.cleaned_data["permission"]

            if recipient == request.user:

                form.add_error(
                    "recipient",
                    "You cannot share a document with yourself."
                )

            else:

                share, created = DocumentShare.objects.get_or_create(
                    document=document,
                    shared_with=recipient,
                    defaults={
                        "shared_by": request.user,
                        "permission": permission,
                        "is_active": True
                    }
                )

                if not created:

                    share.shared_by = request.user
                    share.permission = permission
                    share.is_active = True
                    share.save()

                record_audit_event(
                    actor=request.user,
                    event_type="DOCUMENT_SHARED",
                    details={
                        "recipient": recipient.username,
                        "permission": permission
                    },
                    target_document_id=document.id
                )

                messages.success(
                    request,
                    "Document shared successfully."
                )

                return redirect(
                    "sharing:share",
                    document_id=document.id
                )

    else:
        form = DocumentShareForm()

    active_shares = DocumentShare.objects.filter(
        document=document,
        is_active=True
    ).select_related("shared_with", "shared_by")

    return render(
        request,
        "sharing/share_document.html",
        {
            "document": document,
            "form": form,
            "active_shares": active_shares
        }
    )


@login_required
def shared_documents(request):

    shares = DocumentShare.objects.filter(
        shared_with=request.user,
        is_active=True
    ).select_related(
        "document",
        "shared_by"
    )

    return render(
        request,
        "sharing/shared_documents.html",
        {"shares": shares}
    )


@login_required
@require_POST
def revoke_share(request, share_id):

    share = get_object_or_404(
        DocumentShare,
        id=share_id,
        document__owner=request.user,
        is_active=True
    )

    document_id = share.document_id

    share.is_active = False
    share.save()

    record_audit_event(
        actor=request.user,
        event_type="DOCUMENT_SHARE_REVOKED",
        details={
            "recipient": share.shared_with.username,
            "permission": share.permission
        },
        target_document_id=document_id
    )

    messages.success(
        request,
        "Document access revoked successfully."
    )

    return redirect(
        "sharing:share",
        document_id=document_id
    )
