
from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.http import HttpResponseNotAllowed

from documents.models import Document
from audit.models import AuditLog
from .models import DocumentShare
from .permissions import (
    can_view_document,
    can_edit_document,
)


class DocumentSharingTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            password="TestPassword123!"
        )

        self.recipient = User.objects.create_user(
            username="recipient",
            password="TestPassword123!"
        )

        self.other_user = User.objects.create_user(
            username="other",
            password="TestPassword123!"
        )

        self.document = Document.objects.create(
            owner=self.owner,
            title="Test Document",
            original_filename="test.pdf"
        )

        self.share_url = reverse(
            "sharing:share",
            args=[self.document.id]
        )

    def test_owner_can_share_document(self):
        self.client.login(
            username="owner",
            password="TestPassword123!"
        )

        response = self.client.post(
            self.share_url,
            {
                "recipient": "recipient",
                "permission": DocumentShare.VIEWER
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            DocumentShare.objects.filter(
                document=self.document,
                shared_with=self.recipient,
                permission=DocumentShare.VIEWER,
                is_active=True
            ).exists()
        )

    def test_viewer_can_view_but_cannot_edit(self):
        DocumentShare.objects.create(
            document=self.document,
            shared_by=self.owner,
            shared_with=self.recipient,
            permission=DocumentShare.VIEWER
        )

        self.assertTrue(
            can_view_document(self.recipient, self.document)
        )

        self.assertFalse(
            can_edit_document(self.recipient, self.document)
        )

    def test_editor_can_view_and_edit(self):
        DocumentShare.objects.create(
            document=self.document,
            shared_by=self.owner,
            shared_with=self.recipient,
            permission=DocumentShare.EDITOR
        )

        self.assertTrue(
            can_view_document(self.recipient, self.document)
        )

        self.assertTrue(
            can_edit_document(self.recipient, self.document)
        )

    def test_owner_can_view_and_edit(self):
        self.assertTrue(
            can_view_document(self.owner, self.document)
        )

        self.assertTrue(
            can_edit_document(self.owner, self.document)
        )

    def test_other_user_cannot_view_or_edit(self):
        self.assertFalse(
            can_view_document(self.other_user, self.document)
        )

        self.assertFalse(
            can_edit_document(self.other_user, self.document)
        )

    def test_invalid_username_is_rejected(self):
        self.client.login(
            username="owner",
            password="TestPassword123!"
        )

        response = self.client.post(
            self.share_url,
            {
                "recipient": "unknown_user",
                "permission": DocumentShare.VIEWER
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(DocumentShare.objects.exists())

    def test_duplicate_share_updates_existing_record(self):
        existing_share = DocumentShare.objects.create(
            document=self.document,
            shared_by=self.owner,
            shared_with=self.recipient,
            permission=DocumentShare.VIEWER
        )

        self.client.login(
            username="owner",
            password="TestPassword123!"
        )

        self.client.post(
            self.share_url,
            {
                "recipient": "recipient",
                "permission": DocumentShare.EDITOR
            }
        )

        existing_share.refresh_from_db()

        self.assertEqual(
            DocumentShare.objects.count(), 1
        )

        self.assertEqual(
            existing_share.permission,
            DocumentShare.EDITOR
        )

    def test_owner_can_revoke_share(self):
        share = DocumentShare.objects.create(
            document=self.document,
            shared_by=self.owner,
            shared_with=self.recipient,
            permission=DocumentShare.VIEWER
        )

        self.client.login(
            username="owner",
            password="TestPassword123!"
        )

        response = self.client.post(
            reverse("sharing:revoke", args=[share.id])
        )

        self.assertEqual(response.status_code, 302)

        share.refresh_from_db()

        self.assertFalse(share.is_active)

        self.assertFalse(
            can_view_document(self.recipient, self.document)
        )

    def test_non_owner_cannot_revoke_share(self):
        share = DocumentShare.objects.create(
            document=self.document,
            shared_by=self.owner,
            shared_with=self.recipient,
            permission=DocumentShare.VIEWER
        )

        self.client.login(
            username="other",
            password="TestPassword123!"
        )

        response = self.client.post(
            reverse("sharing:revoke", args=[share.id])
        )

        self.assertEqual(response.status_code, 404)

        share.refresh_from_db()

        self.assertTrue(share.is_active)

    def test_sharing_creates_audit_log(self):
        self.client.login(
            username="owner",
            password="TestPassword123!"
        )

        self.client.post(
            self.share_url,
            {
                "recipient": "recipient",
                "permission": DocumentShare.VIEWER
            }
        )

        self.assertTrue(
            AuditLog.objects.filter(
                event_type="DOCUMENT_SHARED",
                actor=self.owner
            ).exists()
        )

    def test_shared_documents_page(self):
        DocumentShare.objects.create(
            document=self.document,
            shared_by=self.owner,
            shared_with=self.recipient,
            permission=DocumentShare.VIEWER
        )

        self.client.login(
            username="recipient",
            password="TestPassword123!"
        )

        response = self.client.get(
            reverse("sharing:shared")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Document")
