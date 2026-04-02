from django import forms
from .models import Service, ServiceProvider , ProviderService
from django.core.exceptions import ValidationError
from django.forms.widgets import ClearableFileInput

class ClearCheckboxOnlyFileInput(ClearableFileInput):
    template_name = 'widgets/clear_only_file_input.html'

class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ["name", "description", "service_img", "is_featured"]
        labels = {
            'service_img': 'Service image',
        }
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "w-full border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-400"
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "w-full border border-gray-300 rounded px-3 py-2 h-24 resize-none focus:outline-none focus:ring-2 focus:ring-blue-400"
                }
            ),
            "service_img": ClearCheckboxOnlyFileInput(
                attrs={
                    "class": (
                        "block w-full text-sm text-gray-500 "
                        "file:mr-4 file:py-2 file:px-4 "
                        "file:rounded file:border-0 "
                        "file:text-sm file:font-semibold "
                        "file:bg-blue-50 file:text-blue-700 "
                        "border border-gray-300 rounded "
                        "hover:file:bg-blue-100"
                    )
                }
            ),
            "is_featured": forms.CheckboxInput(
                attrs={"class": "h-3 w-3 text-blue-600"}
            ),
        }

    def clean_name(self):
        name = self.cleaned_data.get('name')
        qs = Service.objects.filter(name=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError(f"'{name}' already exists. Please choose a different name.")
        return name

class ServiceProviderForm(forms.ModelForm):
    class Meta:
        model = ServiceProvider
        fields = ["bio"]
        widgets = {
            "bio": forms.Textarea(
                attrs={
                    "class": "w-full border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-400"
                }
            ),
        }

class ProviderServiceForm(forms.ModelForm):
    class Meta:
        model = ProviderService
        fields = ['service', 'price_per_hour']

    def __init__(self, *args, **kwargs):
        provider = kwargs.pop('provider', None)  # accept provider instance
        super().__init__(*args, **kwargs)
        if provider:
            # exclude services the provider already has
            existing_services = provider.services.values_list('service_id', flat=True)
            self.fields['service'].queryset = Service.objects.exclude(id__in=existing_services)
