
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from audit.models import AuditLog
from sharing.models import DocumentShare
from documents.models import Document


class DocumentEditSecurityTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="edit_owner",
            password="TestPassword123!"
        )

        self.editor = User.objects.create_user(
            username="edit_editor",
            password="TestPassword123!"
        )

        self.viewer = User.objects.create_user(
            username="edit_viewer",
            password="TestPassword123!"
        )

        self.other_user = User.objects.create_user(
            username="edit_other",
            password="TestPassword123!"
        )

        self.document = Document.objects.create(
            owner=self.owner,
            title="Security Test Document",
            original_filename="original.pdf"
        )

        self.edit_url = reverse(
            "documents:edit",
            args=[self.document.id]
        )

    def create_share(self, user, permission):
        return DocumentShare.objects.create(
            document=self.document,
            shared_by=self.owner,
            shared_with=user,
            permission=permission
        )

    def get_uploaded_file(self):
        return SimpleUploadedFile(
            "replacement.pdf",
            b"Updated secure document content",
            content_type="application/pdf"
        )

    def perform_successful_replacement(self, user):
        old_storage_key = self.document.storage_key

        self.client.force_login(user)

        with patch(
            "documents.views.encrypt_and_store",
            return_value={
                "content_type": "application/pdf",
                "file_size": 32
            }
        ) as encrypt_mock, patch(
            "documents.views.delete_encrypted_file"
        ) as delete_mock:

            response = self.client.post(
                self.edit_url,
                {
                    "file": self.get_uploaded_file()
                }
            )

            self.assertEqual(response.status_code, 302)
            encrypt_mock.assert_called_once()
            delete_mock.assert_called_once()

            self.assertEqual(
                delete_mock.call_args.args[0].storage_key,
                old_storage_key
            )

        self.document.refresh_from_db()

        self.assertNotEqual(
            self.document.storage_key,
            old_storage_key
        )

        self.assertEqual(
            self.document.original_filename,
            "replacement.pdf"
        )

        self.assertTrue(
            AuditLog.objects.filter(
                event_type="DOCUMENT_MODIFIED",
                actor=user,
                target_document_id=str(self.document.id)
            ).exists()
        )

    def test_owner_can_replace_document(self):
        self.perform_successful_replacement(self.owner)

    def test_editor_can_replace_document(self):
        self.create_share(
            self.editor,
            DocumentShare.EDITOR
        )

        self.perform_successful_replacement(self.editor)

    def test_viewer_cannot_replace_document(self):
        self.create_share(
            self.viewer,
            DocumentShare.VIEWER
        )

        self.client.force_login(self.viewer)

        with patch(
            "documents.views.encrypt_and_store"
        ) as encrypt_mock:

            response = self.client.post(
                self.edit_url,
                {
                    "file": self.get_uploaded_file()
                }
            )

            self.assertEqual(response.status_code, 404)
            encrypt_mock.assert_not_called()

    def test_unrelated_user_cannot_replace_document(self):
        self.client.force_login(self.other_user)

        with patch(
            "documents.views.encrypt_and_store"
        ) as encrypt_mock:

            response = self.client.post(
                self.edit_url,
                {
                    "file": self.get_uploaded_file()
                }
            )

            self.assertEqual(response.status_code, 404)
            encrypt_mock.assert_not_called()

    def test_revoked_editor_cannot_replace_document(self):
        share = self.create_share(
            self.editor,
            DocumentShare.EDITOR
        )

        share.is_active = False
        share.save(update_fields=["is_active"])

        self.client.force_login(self.editor)

        with patch(
            "documents.views.encrypt_and_store"
        ) as encrypt_mock:

            response = self.client.post(
                self.edit_url,
                {
                    "file": self.get_uploaded_file()
                }
            )

            self.assertEqual(response.status_code, 404)
            encrypt_mock.assert_not_called()
