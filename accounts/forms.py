from django import forms
import re
from django.core.validators import validate_email
from django.contrib.auth.password_validation import validate_password
from .models import User
from services.models import ServiceProvider, Service,Review
from django.core.exceptions import ValidationError
from django.contrib.auth.forms import PasswordResetForm,SetPasswordForm
from common.choices import USER_ROLE
CUSTOM_CSS = 'w-full border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-400'

class BaseUserForm(forms.ModelForm):
    # share validation for all user forms
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Email is already registered.")
        return email

    def clean_password2(self):
        p1 = self.cleaned_data.get("password1")
        p2 = self.cleaned_data.get("password2")
        if not p1 or not p2 or p1 != p2:
            raise forms.ValidationError("Passwords do not match.")
        return p2

    def clean_phone_no(self):
        phone_no = self.cleaned_data.get('phone_no')

        # Remove spaces and dashes (normalize input)
        phone_no = re.sub(r'[\s\-]', '', phone_no)

        # Check if phone number starts with 09 and is at least 9 digits (including 09)
        if not re.match(r'^09\d{7,}$', phone_no):
             raise ValidationError("Enter a valid Myanmar phone number (must start with 09 and be at least 9 digits).")

        # Check for duplicate in database
        if User.objects.filter(phone_no=phone_no).exists():
            raise ValidationError("Phone Number is already registered.")

        return phone_no
class LoginForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': CUSTOM_CSS
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class':CUSTOM_CSS
        })
    )

class RegisterForm(BaseUserForm):
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': CUSTOM_CSS}),
        validators=[validate_password],
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': CUSTOM_CSS}),
        validators=[validate_password],
    )
    class Meta:
        model = User
        fields = ['name', 'email', 'phone_no']
        widgets = {
            'name': forms.TextInput(attrs={'class': CUSTOM_CSS}),
            'email': forms.EmailInput(attrs={'class': CUSTOM_CSS}),
            'phone_no': forms.TextInput(attrs={'class': CUSTOM_CSS}),
        }
class CustomPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-3 py-2 border border-gray-300 rounded',
            'placeholder': 'Enter your email',
        })
    )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        try:
            user = User.objects.get(email=email)
            if not user.is_active:
                raise forms.ValidationError(
                    "This account is not active. Please contact support."
                )
        except User.DoesNotExist:
            raise forms.ValidationError(
                "This email does not exist in our system. Please check and try again."
            )
        return email

class CustomSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['new_password1'].widget.attrs.update({
            'class': 'w-full px-3 py-2 border border-gray-300 rounded',
            'placeholder': 'Enter new password',
        })
        self.fields['new_password2'].widget.attrs.update({
            'class': 'w-full px-3 py-2 border border-gray-300 rounded',
            'placeholder': 'Confirm new password',
        })

class ProviderRegisterForm(BaseUserForm):
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': CUSTOM_CSS}),
        validators=[validate_password])

    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': CUSTOM_CSS}),
        validators=[validate_password])

    services = forms.ModelMultipleChoiceField(
        queryset=Service.objects.all(),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'hidden peer'}),  # hide default checkbox
        required=True,
        label="Services Offered"
    )


    class Meta:
        model = User
        fields =['name','email','phone_no','profile_image']
        widgets = {
            "name": forms.TextInput(attrs={'class': CUSTOM_CSS}),
            'email': forms.EmailInput(attrs={'class': CUSTOM_CSS}),
            'phone_no': forms.TextInput(attrs={'class': CUSTOM_CSS}),
         }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['profile_image'].required = True  # Make image mandatory

    def clean_password2(self):
        p1 = self.cleaned_data.get("password1")
        p2 = self.cleaned_data.get("password2")
        if not p1 or not p2 or p1 != p2:
            raise forms.ValidationError("Passwords do not match.")
        return p2

    def save(self, commit=True):
        return User.objects.create_user(
            email=self.cleaned_data['email'],
            name=self.cleaned_data['name'],
            phone_no=self.cleaned_data['phone_no'],
            password=self.cleaned_data['password1'],
            role=USER_ROLE.Provider,
            profile_image=self.cleaned_data.get('profile_image')
    )

class ProfileForm(forms.ModelForm):
    name = forms.CharField(
        max_length=60,
        widget=forms.TextInput(
            attrs={
                "class": "mt-1 block w-full rounded-md border border-gray-300 px-4 py-2 text-gray-900 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500",
            }
        )
    )
    class Meta:
        model = User
        fields = ["name", "email", "phone_no", "profile_image"]
        widgets = {
            "email": forms.EmailInput(
                attrs={
                    "class": "mt-1 block w-full rounded-md border border-gray-300 px-4 py-2 text-gray-900 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500",
                }
            ),
            "phone_no": forms.TextInput(
                attrs={
                    "class": "mt-1 block w-full rounded-md border border-gray-300 px-4 py-2 text-gray-900 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500",
                }
            ),
            "profile_image": forms.ClearableFileInput(
                attrs={
                    "class": "block w-full text-gray-600 text-sm",
                }
            ),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        # Exclude current user instance from check (when updating)
        qs = User.objects.filter(email=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Email is already registered.")
        return email

    def clean_phone_no(self):
        phone_no = self.cleaned_data.get('phone_no')

        # Remove spaces and dashes (normalize input)
        phone_no = re.sub(r'[\s\-]', '', phone_no)

        # Check if phone number starts with 09 and is at least 9 digits (including 09)
        if not re.match(r'^09\d{7,}$', phone_no):
             raise ValidationError("Enter a valid Myanmar phone number (must start with 09 and be at least 9 digits).")

        # Check for duplicate in database
        qs = User.objects.filter(phone_no=phone_no)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError("Phone Number is already registered.")

        return phone_no

from django.contrib.gis.geos import Point
from geopy.geocoders import Nominatim

from django import forms
from django.contrib.gis.geos import Point
from geopy.geocoders import Nominatim
from services.models import ServiceProvider

class ProviderProfileForm(ProfileForm):
    bio = forms.CharField(
        widget=forms.Textarea(attrs={
            "class": "mt-1 block w-full rounded-md border border-gray-300 px-4 py-2",
            "rows": 3
        }),
        required=False
    )
    latitude = forms.FloatField(widget=forms.HiddenInput(), required=False)
    longitude = forms.FloatField(widget=forms.HiddenInput(), required=False)

    class Meta(ProfileForm.Meta):
        fields = ProfileForm.Meta.fields + ["bio"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance
        try:
            sp = user.serviceprovider
            self.fields['bio'].initial = sp.bio
            if sp.location:
                self.fields['latitude'].initial = sp.location.y
                self.fields['longitude'].initial = sp.location.x
        except ServiceProvider.DoesNotExist:
            pass

    def save(self, commit=True):
        user = super().save(commit=commit)
        bio = self.cleaned_data.get('bio')
        lat = self.cleaned_data.get('latitude')
        lon = self.cleaned_data.get('longitude')

        sp, created = ServiceProvider.objects.get_or_create(user=user)
        sp.bio = bio

        if lat and lon:
            sp.location = Point(lon, lat, srid=4326)
            # Reverse geocode for service area
            geolocator = Nominatim(user_agent="local-service-finder")
            location = geolocator.reverse((lat, lon), language="en")
            if location and "address" in location.raw:
                address = location.raw["address"]
                sp.service_area = address.get("suburb") or address.get("city") or address.get("state")

        if commit:
            sp.save()
        return user


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating','comment']
        widgets = {
            'rating': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'comment': forms.Textarea(attrs={'class': 'p-4 w-full rounded-lg border-2 border-gray-300 shadow-sm focus:border-indigo-500 focus:ring focus:ring-indigo-200 focus:ring-opacity-50', 'rows': 5}),
        }

    def clean_comment(self):
        comment = self.cleaned_data.get('comment', '').strip()
        if not comment:
            raise forms.ValidationError("Comment cannot be empty.")
        return comment