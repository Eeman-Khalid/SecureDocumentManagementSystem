
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.contrib.auth.models import User
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from audit.models import AuditLog
from .models import Document
from .services import (
    encrypt_and_store,
    decrypt_document,
    delete_encrypted_file,
    get_storage_paths,
    DocumentIntegrityError,
)


class DocumentSecurityTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            password="TestPassword123!"
        )

        self.other_user = User.objects.create_user(
            username="otheruser",
            password="TestPassword123!"
        )

        self.document = Document.objects.create(
            owner=self.owner,
            title="Confidential Report",
            original_filename="report.pdf",
            content_type="application/pdf",
            file_size=1024
        )

    def test_owner_can_download_document(self):
        self.client.force_login(self.owner)

        with patch(
            "documents.views.decrypt_document",
            return_value=b"Confidential content"
        ):
            response = self.client.get(
                reverse(
                    "documents:download",
                    args=[self.document.id]
                )
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"Confidential content")

    def test_other_user_cannot_download_document(self):
        self.client.force_login(self.other_user)

        with patch("documents.views.decrypt_document") as mock_decrypt:
            response = self.client.get(
                reverse(
                    "documents:download",
                    args=[self.document.id]
                )
            )

        self.assertEqual(response.status_code, 404)
        mock_decrypt.assert_not_called()

    def test_other_user_cannot_delete_document(self):
        self.client.force_login(self.other_user)

        with patch(
            "documents.views.delete_encrypted_file"
        ) as mock_delete:
            response = self.client.post(
                reverse(
                    "documents:delete",
                    args=[self.document.id]
                )
            )

        self.assertEqual(response.status_code, 404)
        mock_delete.assert_not_called()

        self.assertTrue(
            Document.objects.filter(id=self.document.id).exists()
        )

    def test_owner_can_delete_document(self):
        self.client.force_login(self.owner)

        with patch("documents.views.delete_encrypted_file"):
            response = self.client.post(
                reverse(
                    "documents:delete",
                    args=[self.document.id]
                )
            )

        self.assertRedirects(
            response,
            reverse("documents:list")
        )

        self.assertFalse(
            Document.objects.filter(id=self.document.id).exists()
        )


class DocumentEncryptionTests(TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)

        self.settings_override = override_settings(
            PRIVATE_STORAGE_ROOT=self.temp_directory.name
        )
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)

        self.owner = User.objects.create_user(
            username="encryption_owner",
            password="TestPassword123!"
        )

        self.document = Document.objects.create(
            owner=self.owner,
            title="Secret Document",
            original_filename="secret.txt",
            content_type="text/plain"
        )

        self.plaintext = b"This is confidential document content."

        uploaded_file = SimpleUploadedFile(
            "secret.txt",
            self.plaintext,
            content_type="text/plain"
        )

        encrypt_and_store(
            uploaded_file,
            self.document.storage_key
        )

        self.encrypted_path, self.key_path = get_storage_paths(
            self.document.storage_key
        )

    def test_encryption_and_decryption_round_trip(self):
        decrypted_content = decrypt_document(self.document)

        self.assertEqual(
            decrypted_content,
            self.plaintext
        )

    def test_plaintext_is_not_stored(self):
        encrypted_content = self.encrypted_path.read_bytes()

        self.assertNotIn(
            self.plaintext,
            encrypted_content
        )

        self.assertNotEqual(
            encrypted_content,
            self.plaintext
        )

    def test_ciphertext_tampering_is_detected(self):
        encrypted_content = bytearray(
            self.encrypted_path.read_bytes()
        )

        encrypted_content[-1] ^= 1

        self.encrypted_path.write_bytes(encrypted_content)

        with self.assertRaises(DocumentIntegrityError):
            decrypt_document(self.document)

    def test_wrapped_key_tampering_is_detected(self):
        wrapped_key = bytearray(
            self.key_path.read_bytes()
        )

        wrapped_key[-1] ^= 1

        self.key_path.write_bytes(wrapped_key)

        with self.assertRaises(DocumentIntegrityError):
            decrypt_document(self.document)

    def test_encrypted_files_are_deleted(self):
        self.assertTrue(self.encrypted_path.exists())
        self.assertTrue(self.key_path.exists())

        delete_encrypted_file(self.document)

        self.assertFalse(self.encrypted_path.exists())
        self.assertFalse(self.key_path.exists())

class DocumentAuditIntegrationTests(TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)

        self.settings_override = override_settings(
            PRIVATE_STORAGE_ROOT=self.temp_directory.name
        )
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)

        self.owner = User.objects.create_user(
            username="audit_owner",
            password="TestPassword123!"
        )

        self.client.force_login(self.owner)

        self.document = Document.objects.create(
            owner=self.owner,
            title="Audit Test Document",
            original_filename="audit_test.txt",
            content_type="text/plain"
        )

        uploaded_file = SimpleUploadedFile(
            "audit_test.txt",
            b"Confidential audit test content.",
            content_type="text/plain"
        )

        encrypt_and_store(
            uploaded_file,
            self.document.storage_key
        )

    def test_successful_upload_creates_audit_event(self):

        uploaded_file = SimpleUploadedFile(
            "new_report.txt",
            b"New confidential report.",
            content_type="text/plain"
        )

        response = self.client.post(
            reverse("documents:upload"),
            {
                "title": "New Report",
                "file": uploaded_file
            }
        )

        self.assertRedirects(
            response,
            reverse("documents:list")
        )

        audit_record = AuditLog.objects.get(
            event_type="DOCUMENT_UPLOADED"
        )

        self.assertEqual(
            audit_record.actor,
            self.owner
        )

        self.assertEqual(
            audit_record.details["filename"],
            "new_report.txt"
        )

    def test_successful_download_creates_audit_event(self):

        response = self.client.get(
            reverse(
                "documents:download",
                args=[self.document.id]
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.content,
            b"Confidential audit test content."
        )

        audit_record = AuditLog.objects.get(
            event_type="DOCUMENT_DOWNLOADED"
        )

        self.assertEqual(
            audit_record.actor,
            self.owner
        )

        self.assertEqual(
            audit_record.target_document_id,
            str(self.document.id)
        )

    def test_successful_delete_creates_audit_event(self):

        response = self.client.post(
            reverse(
                "documents:delete",
                args=[self.document.id]
            )
        )

        self.assertRedirects(
            response,
            reverse("documents:list")
        )

        self.assertFalse(
            Document.objects.filter(
                id=self.document.id
            ).exists()
        )

        audit_record = AuditLog.objects.get(
            event_type="DOCUMENT_DELETED"
        )

        self.assertEqual(
            audit_record.actor,
            self.owner
        )

        self.assertEqual(
            audit_record.target_document_id,
            str(self.document.id)
        )
