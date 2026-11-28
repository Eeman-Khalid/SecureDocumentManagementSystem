
from unittest.mock import patch

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from .models import Document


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
