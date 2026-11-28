
from django.test import TestCase
from django.contrib.auth.models import User

from .models import AuditLog
from .services import record_audit_event, verify_audit_chain


class AuditIntegrityTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="audituser",
            password="TestPassword123!"
        )

    def test_empty_audit_chain_is_valid(self):
        result = verify_audit_chain()

        self.assertTrue(result["valid"])
        self.assertEqual(result["verified_records"], 0)

    def test_valid_audit_chain(self):
        record_audit_event(
            self.user,
            "DOCUMENT_UPLOADED",
            {"filename": "report.pdf"}
        )

        record_audit_event(
            self.user,
            "DOCUMENT_DOWNLOADED",
            {"filename": "report.pdf"}
        )

        result = verify_audit_chain()

        self.assertTrue(result["valid"])
        self.assertEqual(result["verified_records"], 2)

    def test_modified_record_is_detected(self):
        record = record_audit_event(
            self.user,
            "DOCUMENT_UPLOADED",
            {"filename": "report.pdf"}
        )

        # Simulate unauthorized database modification
        AuditLog.objects.filter(pk=record.pk).update(
            details={"filename": "modified.pdf"}
        )

        result = verify_audit_chain()

        self.assertFalse(result["valid"])
        self.assertEqual(result["failed_record_id"], record.id)
        self.assertEqual(
            result["reason"],
            "Record content has been modified."
        )

    def test_modified_previous_hash_is_detected(self):
        first = record_audit_event(
            self.user,
            "DOCUMENT_UPLOADED",
            {"filename": "first.pdf"}
        )

        second = record_audit_event(
            self.user,
            "DOCUMENT_DOWNLOADED",
            {"filename": "second.pdf"}
        )

        # Simulate tampering with the hash-chain link
        AuditLog.objects.filter(pk=second.pk).update(
            previous_hash="f" * 64
        )

        result = verify_audit_chain()

        self.assertFalse(result["valid"])
        self.assertEqual(result["failed_record_id"], second.id)
        self.assertEqual(
            result["reason"],
            "Previous hash mismatch."
        )
