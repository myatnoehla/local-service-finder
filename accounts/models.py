from django.db import models
from django.contrib.auth.models import BaseUserManager,AbstractBaseUser,PermissionsMixin
from django.utils import timezone
from common.choices import USER_ROLE
import os
class UserManager(BaseUserManager):
    def create_user(self, email, name, password=None, phone_no=None, role=USER_ROLE.User, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email,name=name,phone_no=phone_no,role=role, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self,email,name,password=None,**extra_fields):
        extra_fields.setdefault('role',USER_ROLE.Admin)
        extra_fields.setdefault('is_staff',True)
        extra_fields.setdefault('is_superuser',True)
        return self.create_user(email,name,password, **extra_fields)

class User(AbstractBaseUser,PermissionsMixin):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=100)
    phone_no = models.CharField(max_length=20,unique=True)
    profile_image = models.ImageField(upload_to = "profiles/", blank=True, null=True)
    role = models.IntegerField(choices=USER_ROLE.choices, default=USER_ROLE.User)
    created_at = models.DateTimeField(auto_now_add=True)  # set once on creation
    updated_at = models.DateTimeField(auto_now=True)      # updates on every save
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)  # Required for admin login
    is_verified = models.BooleanField(default=True)  # ✅ for email verification

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name', 'phone_no']

    objects = UserManager()

    def __str__(self):
        return self.email

     # Delete related image if service is deleted
    def delete(self, *args, **kwargs):
        if self.profile_image and self.profile_image.path and os.path.isfile(self.profile_image.path):
            os.remove(self.profile_image.path)
        super().delete(*args, **kwargs)


