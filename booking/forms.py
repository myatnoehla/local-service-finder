# forms.py
from django import forms
from services.models import Booking
from django.utils import timezone

class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["preferred_time", "notes"]
        widgets = {
        "preferred_time": forms.DateTimeInput(
            attrs={
                "type": "datetime-local",
                "class": "w-full border border-gray-300 rounded-lg p-2 focus:ring-blue-500 focus:border-blue-500"
            }
        ),
        "notes": forms.Textarea(
            attrs={
                "rows": 3,
                "class": "w-full border border-gray-300 rounded-lg p-2 focus:ring-blue-500 focus:border-blue-500"
            }
        ),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        now = timezone.localtime().strftime("%Y-%m-%dT%H:%M")

        if not self.instance or not self.instance.pk:
            self.fields["preferred_time"].widget.attrs["min"] = now

        elif self.instance.preferred_time and self.instance.preferred_time >= timezone.now():
            self.fields["preferred_time"].widget.attrs["min"] = now


    def clean_preferred_time(self):
        preferred_time = self.cleaned_data["preferred_time"]
        if preferred_time < timezone.now():
            if self.instance and self.instance.pk and preferred_time == self.instance.preferred_time:
                return preferred_time
            raise forms.ValidationError("You cannot select a past date or time.")
        return preferred_time
