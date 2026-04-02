from django.db import models

class USER_ROLE(models.IntegerChoices):
    User = 0, "User"
    Admin = 1, "Admin"
    Provider = 2, "Provider"
