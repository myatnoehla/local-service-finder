from django import forms
from .models import FAQ
class Faq_form(forms.ModelForm):
    class Meta:
        model = FAQ
        fields = ["question","answer"]
        widgets = {
            'question': forms.TextInput(attrs={'class': 'p-4 w-full rounded-lg border-1 border-gray-300 focus:border-indigo-500 focus:ring focus:ring-indigo-200 focus:ring-opacity-50'}),
            'answer': forms.Textarea(attrs={'class': 'p-4 w-full rounded-lg border-1 border-gray-300 focus:border-indigo-500 focus:ring focus:ring-indigo-200 focus:ring-opacity-50', 'rows': 5}),
        }