# Local Service Finder Setup Guide

```bash
1. 🔃 Clone the Repository
    git clone https://github.com/AungKyawSoeOo/local-service-finder.git
    cd local-service-finder

2. 📂 Install Tailwind Dependencies
   cd theme/static_src
   npm install

3. Pull git
  git pull origin main

4. 📂 Install Python Dependencies
   cd ../..
   pip install -r requirements.txt

5. 🚀 Build Tailwind in Dev Mode
   python manage.py tailwind build

6. 🚀 Start Tailwind in Dev Mode
   python manage.py tailwind start

7. 🚀 Start Django
   python manage.py runserver

8. 🔗 Useful Links
   👉 https://django-tailwind.readthedocs.io/en/latest/installation.html

9. Google sheet for project
   👉 https://docs.google.com/spreadsheets/d/1GWL7Pm_mWDyn7mt6NSIFap7haTW2pVxFRyVNX8hZbVs/edit?gid=0#gid=0
```

# Notification Setup Guide
```bash
1. Install Python Dependencies
   pip install -r requirements.txt

2. make migrate

3. Install redis(Redis-x...zip) and run redis-server.exe
   👉 https://github.com/tporadowski/redis/releases

4. Vist to this url to setup schedule
   👉 http://localhost:8000/schedule

5. Run celery worker at cmd (at project folder that run python manage.py)
   👉 celery -A local_service_finder worker -l info --pool=solo

6. Run celery beat scheduler (at project folder that run python manage.py)
   👉 celery -A local_service_finder beat -l INFO --scheduler django_celery_beat.schedulers:DatabaseScheduler

7. Useful link
   👉 https://github.com/celery/django-celery-beat
```

# PostGIS Setup (Geolocation Support)
```bash
PostGIS is required for PostgreSQL GIS features in this project.
1. Download PostGIS
   👉 https://www.bostongis.com/PrinterFriendly.aspx?content_name=postgis_tut01

2. Enable PostGIS extension in your database
   👉  CREATE EXTENSION postgis;
```

#  GDAL  (For GIS / Location Features)
```bash
1. Download OSGeo4W installer:
   👉 https://trac.osgeo.org/osgeo4w

2. Run the installer:
   Choose Express Install
   Install GDAL

3. Update Django settings.py with the library paths
   👉 GDAL_LIBRARY_PATH = r"C:\...\OSGeo4W\bin\gdal312.dll"
   👉 GEOS_LIBRARY_PATH = r"C:\...\OSGeo4W\bin\geos_c.dll"
```

# pgvector Setup (Vector Search)
```bash
pgvector is required for vector embeddings and similarity search.
1. Download pgvector
   GitHub repository(check manual from here also):
   👉 https://github.com/pgvector/pgvector

2. Enable pgvector in your database
   👉 CREATE EXTENSION vector;
```