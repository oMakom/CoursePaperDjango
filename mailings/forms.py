from django import forms
from django.forms import ModelForm

from mailings.models import Recipient


class RecipientForm(ModelForm):
    class Meta:
        model = Recipient
        fields = ("email", "full_name", "comment")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})