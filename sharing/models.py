from django.db import models
from django.contrib.auth.models import User
from django.db.models import Q

from documents.models import Document


class DocumentShare(models.Model):

    VIEWER = "viewer"
    EDITOR = "editor"

    PERMISSION_CHOICES = [
        (VIEWER, "Viewer"),
        (EDITOR, "Editor"),
    ]

    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name="shares"
    )

    shared_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sent_document_shares"
    )

    shared_with = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="received_document_shares"
    )

    permission = models.CharField(
        max_length=10,
        choices=PERMISSION_CHOICES,
        default=VIEWER
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["document", "shared_with"],
                name="unique_document_share_recipient"
            )
        ]

    def __str__(self):
        return (
            f"{self.document.title} shared with "
            f"{self.shared_with.username} ({self.permission})"
        )