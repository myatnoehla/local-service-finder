import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'local_service_finder.settings')

app = Celery('local_service_finder')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
