
from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "actor",
        "event_type",
        "target_document_id",
        "created_at",
        "entry_hash",
    )

    list_filter = ("event_type", "created_at")

    search_fields = (
        "event_type",
        "target_document_id",
        "actor__username",
    )

    readonly_fields = (
        "actor",
        "event_type",
        "details",
        "target_document_id",
        "created_at",
        "previous_hash",
        "entry_hash",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
