import os
from django import forms
from .models import Document


ALLOWED_EXTENSIONS = [
    ".pdf", ".doc", ".docx", ".txt",
    ".xlsx", ".pptx", ".png", ".jpg", ".jpeg"
]


def validate_document_file(uploaded_file):
    if uploaded_file.size > 20 * 1024 * 1024:
        raise forms.ValidationError(
            "File size cannot exceed 20 MB."
        )

    extension = os.path.splitext(uploaded_file.name)[1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise forms.ValidationError(
            "This file type is not supported."
        )

    return uploaded_file


class DocumentUploadForm(forms.ModelForm):
    file = forms.FileField(required=True)

    class Meta:
        model = Document
        fields = ["title"]

    def clean_file(self):
        return validate_document_file(
            self.cleaned_data["file"]
        )


class DocumentReplaceForm(forms.Form):
    file = forms.FileField(required=True)

    def clean_file(self):
        return validate_document_file(
            self.cleaned_data["file"]
        )
