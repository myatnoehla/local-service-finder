import os
from django.db import models
from accounts.models import User
from local_service_finder.base_model import BaseModel
from django.utils import timezone
from datetime import timedelta
from pgvector.django import VectorField
from sentence_transformers import SentenceTransformer
from decimal import Decimal
import secrets
from django.contrib.gis.db import models as gis_models
import os

EMBEDDING_MODEL = SentenceTransformer('all-MiniLM-L6-v2')

class Service(BaseModel):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    service_img = models.ImageField(upload_to='service_images/', blank=True, null=True)
    is_featured = models.BooleanField(default=False)

    def __str__(self):
        return self.name

    # Delete related image if service is deleted
    def delete(self, *args, **kwargs):
        if self.service_img and self.service_img.path and os.path.isfile(self.service_img.path):
            os.remove(self.service_img.path)
        super().delete(*args, **kwargs)

    @property
    def is_most_popular(self):
        """Return True if this service has 10 or more bookings"""
        from .models import Booking
        popular_limit = int(os.getenv("POPULAR_LIMIT", 10))  # default = 10 if not in env
        return Booking.objects.filter(service=self).count() >= popular_limit


class ServiceProvider(BaseModel):
    # Only allow users with role = 2 (i.e., providers) to be linked as service providers.
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, limit_choices_to={"role": 2}
    )
    bio = models.TextField(blank=True, null=True)
    rating = models.FloatField(default=0)
    service_area = models.CharField(max_length=255, blank=True, null=True)
        # Geospatial location
    location = gis_models.PointField(geography=True, null=True, blank=True)
    verification_status = models.IntegerField(
        default=0
    )  # 0=pending, 1=approved, 2=rejected
    embedding = VectorField(dimensions=384, null=True, blank=True)
    
    def save(self, *args, **kwargs):
        # Only save/update the embedding for verifying or any embedded fields changed
        is_update = self.pk is not None
        is_approved_now = self.verification_status == 1
        was_not_approved = 0
        if is_update:
            # Track initial values for dirty fields check
            was_not_approved = self.__initial_verification_status != 1
        fields_changed = bool(self.get_dirty_fields())
        if is_update and is_approved_now and (was_not_approved or fields_changed):
            # Get all provided services
            provider_services = self.services.all().select_related('service')
            service_names = [ps.service.name for ps in provider_services]
            services_text = ", ".join(service_names)

            text_to_embed = f"""
            Provider Profile:
            - Bio: {self.bio}
            - Service Area: {self.service_area}    
            - Services Offered: {services_text}
            """.strip()
            self.embedding = EMBEDDING_MODEL.encode(text_to_embed)

        super().save(*args, **kwargs)
    
    # Method to track initial values
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__initial_bio = ""
        self.__initial_service_area = ""
        self.__initial_verification_status = 0
        self.__initial_services = []
        if self.pk:
            self.__initial_bio = self.bio
            self.__initial_service_area = self.service_area
            self.__initial_services = self.services.all().values_list('service__name', flat=True)
            self.__initial_verification_status = self.verification_status

    def get_dirty_fields(self):
        dirty_fields = {}
        if self.pk:
            if self.bio != self.__initial_bio:
                dirty_fields['bio'] = self.bio
            if self.service_area != self.__initial_service_area:
                dirty_fields['service_area'] = self.service_area
            if set(self.services.all().values_list('service__name', flat=True)) != set(self.__initial_services):
                dirty_fields['services'] = self.services.all().values_list('service__name', flat=True)
        return dirty_fields

    def __str__(self):
        return self.user.name

    @property
    def average_rating(self):
        reviews = self.provider_reviews.all()
        if not reviews.exists():
            return 0
        avg = reviews.aggregate(models.Avg('rating'))['rating__avg']
        return int(round(avg))


class ProviderService(BaseModel):
    provider = models.ForeignKey(
        ServiceProvider, on_delete=models.CASCADE, related_name="services"
    )
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    price_per_hour = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ("provider", "service")

    def save(self, *args, **kwargs):
        # Update the provider embedding when new service is added
        if self.pk is None:
            provider = self.provider
            provider_services = provider.services.all().select_related('service')
            service_names = [ps.service.name for ps in provider_services]
            service_names.append(self.service.name)
            services_text = ", ".join(service_names)

            text_to_embed = f"""
            Provider Profile:
            - Bio: {provider.bio}
            - Service Area: {provider.service_area}
            - Services Offered: {services_text}
            """.strip()
            provider.embedding = EMBEDDING_MODEL.encode(text_to_embed)
            provider.save(update_fields=['embedding'])
            
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        # Update the provider embedding when service is deleted
        provider = self.provider
        provider_services = provider.services.all().select_related('service')
        service_names = [ps.service.name for ps in provider_services]
        service_names.remove(self.service.name)
        services_text = ", ".join(service_names)

        text_to_embed = f"""
        Provider Profile:
        - Bio: {provider.bio}
        - Service Area: {provider.service_area}
        - Services Offered: {services_text}
        """.strip()
        provider.embedding = EMBEDDING_MODEL.encode(text_to_embed)
        provider.save(update_fields=['embedding'])

        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.provider.user.name} - {self.service.name}"


class Booking(BaseModel):
    STATUS_CHOICES = (
        (0, "Pending"),
        (1, "Confirmed"),
        (2, "Completed"),
        (3, "Canceled by User"),
        (4, "Canceled by Provider"),
    )

    CANCELED_BY_CHOICES = (
        ("user", "User"),
        ("provider", "Provider"),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookings")
    provider = models.ForeignKey(
        ServiceProvider, on_delete=models.CASCADE, related_name="bookings"
    )
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    start_time = models.DateTimeField(blank=True, null=True)
    end_time = models.DateTimeField(blank=True, null=True)
    preferred_time = models.DateTimeField(
        default=timezone.now() + timedelta(days=1) # current + 1 day for default
    )
    status = models.IntegerField(choices=STATUS_CHOICES, default=0)
    notes = models.TextField(blank=True, null=True)
    location = models.TextField(default='')
    cancellation_reason = models.TextField(blank=True, null=True)
    verification_code = models.CharField(max_length=20, blank=True, null=True)
    notified_near = models.BooleanField(default=False)
    notified_expired = models.BooleanField(default=False)

    def duration_hours(self):
        """Return duration in hours (decimal)"""
        if self.start_time and self.end_time:
            diff = self.end_time - self.start_time
            return round(diff.total_seconds() / 3600, 2)
        return None

    def provider_service(self):
        return ProviderService.objects.filter(provider=self.provider, service=self.service).first()

    def total_fee(self):
        ps = self.provider_service()
        duration = self.duration_hours()
        if duration is not None and ps:
            # Ensure at least 1 hour is billable
            billable_hours = max(duration, Decimal("1.0"))
            return (billable_hours * Decimal(ps.price_per_hour)).quantize(Decimal("0.01"))
        return None

    def generate_start_code(self):
        """Generate a code for starting the service"""
        code = f"START_{secrets.token_hex(3).upper()}"  # e.g. START_A9F223
        self.verification_code = code
        # self.save(update_fields=["verification_code"])
        return code

    def generate_end_code(self):
        """Generate a code for ending the service"""
        code = f"END_{secrets.token_hex(3).upper()}"  # e.g. END_B8C367
        self.verification_code = code
        # self.save(update_fields=["verification_code"])
        return code

    @property
    def is_expired(self):
        """Return True if booking is still pending and preferred_time has passed"""
        return self.status == 0 and self.preferred_time < timezone.now()

    def __str__(self):
        return f"{self.user.name} booking with {self.provider.user.name}"


class Review(BaseModel):
    REVIEWER_CHOICES = (
        ('user', 'User'),
        ('provider', 'Provider'),
    )
    reviewer_type = models.CharField(max_length=10, choices=REVIEWER_CHOICES,default='user')
    user = models.ForeignKey(User, on_delete=models.CASCADE,related_name="user_reviews")
    provider = models.ForeignKey(
        ServiceProvider, on_delete=models.CASCADE, related_name="provider_reviews"
    )
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE)
    rating = models.IntegerField()
    comment = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Review by {self.user.name} for {self.provider.user.name}"


# mock model need to modify later
class ProviderTimeSlot(BaseModel):
    WEEKDAY_CHOICES = [
        (i, day)
        for i, day in enumerate(
            [
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
                "Sunday",
            ]
        )
    ]

    provider = models.ForeignKey(
        ServiceProvider, on_delete=models.CASCADE, related_name="time_slots"
    )
    weekday = models.IntegerField(choices=WEEKDAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        unique_together = ("provider", "weekday", "start_time", "end_time")

    def __str__(self):
        return f"{self.provider.user.name} - {self.get_weekday_display()}"

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="notifications")
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"Notification for {self.user.name} - {self.message}"

