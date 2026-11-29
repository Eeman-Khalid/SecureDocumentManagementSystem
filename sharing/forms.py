from django import forms
from django.contrib.auth.models import User

from .models import DocumentShare


class DocumentShareForm(forms.Form):

    recipient = forms.CharField(
        max_length=150,
        label="Username"
    )

    permission = forms.ChoiceField(
        choices=DocumentShare.PERMISSION_CHOICES
    )

    def clean_recipient(self):

        username = self.cleaned_data["recipient"].strip()

        try:
            return User.objects.get(username=username)
        except User.DoesNotExist:
            raise forms.ValidationError(
                "No registered user found with this username."
            )