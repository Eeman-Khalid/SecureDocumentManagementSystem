
from django import forms
from .models import Document


class DocumentUploadForm(forms.ModelForm):
    file = forms.FileField(required=True)

    class Meta:
        model = Document
        fields = ["title"]

    def clean_file(self):
        uploaded_file = self.cleaned_data["file"]

        if uploaded_file.size > 20 * 1024 * 1024:
            raise forms.ValidationError(
                "File size cannot exceed 20 MB."
            )

        allowed_extensions = [
            ".pdf", ".doc", ".docx", ".txt",
            ".xlsx", ".pptx", ".png", ".jpg", ".jpeg"
        ]

        import os
        extension = os.path.splitext(uploaded_file.name)[1].lower()

        if extension not in allowed_extensions:
            raise forms.ValidationError(
                "This file type is not supported."
            )

        return uploaded_file
