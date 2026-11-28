
from .models import AuditLog, GENESIS_HASH


def verify_audit_chain():

    records = AuditLog.objects.order_by("id")

    expected_previous_hash = GENESIS_HASH
    verified_count = 0

    for record in records:

        # Check link with previous audit record
        if record.previous_hash != expected_previous_hash:
            return {
                "valid": False,
                "verified_records": verified_count,
                "failed_record_id": record.id,
                "reason": "Previous hash mismatch."
            }

        # Recalculate current record hash
        calculated_hash = record.calculate_hash()

        if record.entry_hash != calculated_hash:
            return {
                "valid": False,
                "verified_records": verified_count,
                "failed_record_id": record.id,
                "reason": "Record content has been modified."
            }

        expected_previous_hash = record.entry_hash
        verified_count += 1

    return {
        "valid": True,
        "verified_records": verified_count,
        "failed_record_id": None,
        "reason": "Audit chain integrity verified."
    }


def record_audit_event(
    actor,
    event_type,
    details=None,
    target_document_id=""
):

    return AuditLog.objects.create(
        actor=actor,
        event_type=event_type,
        details=details or {},
        target_document_id=str(target_document_id)
    )
