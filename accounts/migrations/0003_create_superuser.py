from django.db import migrations
from django.contrib.auth.hashers import make_password
from common.choices import USER_ROLE

def create_superuser(apps, schema_editor):
    # Get historical User model (no manager)
    User = apps.get_model('accounts', 'User')

    if not User.objects.filter(email='admin@gmail.com').exists():
       admin = User.objects.create(
            email='admin@gmail.com',
            name='Admin',
            phone_no='09123456789',
            role=USER_ROLE.Admin,         
            is_superuser=True,       # admin role
            is_staff=True,
            password=make_password('admin')  # hash the password manually
        )
       admin.save()


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_alter_user_phone_no'),
    ]

    operations = [
        migrations.RunPython(create_superuser),
    ]
