from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import AuditLog
from .services import verify_audit_chain


@login_required
def security_activity_view(request):
    activities = AuditLog.objects.filter(
        actor=request.user
    ).order_by("-created_at")

    security_status = verify_audit_chain()

    context = {
        "activities": activities,
        "security_status": security_status,
    }

    return render(
        request,
        "audit/security_activity.html",
        context
    )
