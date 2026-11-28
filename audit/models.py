
import hashlib
import json

from django.db import models, transaction
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone


GENESIS_HASH = "0" * 64


class AuditLog(models.Model):

    actor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_events"
    )

    event_type = models.CharField(max_length=100)

    details = models.JSONField(default=dict, blank=True)

    target_document_id = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(default=timezone.now)

    previous_hash = models.CharField(
        max_length=64,
        editable=False
    )

    entry_hash = models.CharField(
        max_length=64,
        editable=False
    )

    class Meta:
        ordering = ["id"]

    def calculate_hash(self):
        payload = {
            "actor_id": self.actor_id,
            "event_type": self.event_type,
            "details": self.details,
            "target_document_id": self.target_document_id,
            "created_at": self.created_at.isoformat(),
            "previous_hash": self.previous_hash,
        }

        serialized = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":")
        )

        return hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

    def save(self, *args, **kwargs):

        if self.pk is not None:
            raise ValidationError(
                "Existing audit records cannot be modified."
            )

        with transaction.atomic():

            latest = AuditLog.objects.order_by("-id").first()

            if latest:
                self.previous_hash = latest.entry_hash
            else:
                self.previous_hash = GENESIS_HASH

            if not self.created_at:
                self.created_at = timezone.now()

            self.entry_hash = self.calculate_hash()

            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Audit records cannot be deleted."
        )

    def __str__(self):
        return f"{self.event_type} - {self.created_at}"
