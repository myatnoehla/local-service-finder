@ECHO OFF
TITLE Django Full Stack Environment Manager
COLOR 0A

:: --- Configuration ---
SET PROJECT_NAME=local_service_finder

:: --- Detect virtual environment ---
SET VENV_NAME=

IF EXIST ".venv\Scripts\activate.bat" (
    SET VENV_NAME=.venv
) ELSE IF EXIST "venv\Scripts\activate.bat" (
    SET VENV_NAME=venv
)

IF "%VENV_NAME%"=="" (
    ECHO.
    ECHO ERROR: No virtual environment found!
    ECHO Please create one in '.venv' or 'venv' folder.
    ECHO.
    PAUSE
    EXIT /B
)

ECHO Found virtual environment in '%VENV_NAME%' folder.
ECHO.

:: Activate the virtual environment
ECHO Activating virtual environment...
CALL %VENV_NAME%\Scripts\activate.bat
ECHO.

:main_menu
CLS
ECHO ========================================================
ECHO  Django Development Environment
ECHO ========================================================
ECHO.
ECHO Please select an option:
ECHO.
ECHO   1. Start Full Dev with WSGI (Django, Tailwind, Celery)
ECHO   2. Start Full Dev with ASGI (Daphen, Celery)
ECHO   3. Install/Update Dependencies (pip install)
ECHO   4. Run Database Migrations (migrate)
ECHO   5. Full Setup (Install + Migrate)
ECHO   6. Exit
ECHO.
SET /P choice="Enter your choice [1-6]: "

IF "%choice%"=="1" GOTO run_servers
IF "%choice%"=="2" GOTO run_servers_daphen
IF "%choice%"=="3" GOTO install_deps
IF "%choice%"=="4" GOTO run_migrations
IF "%choice%"=="5" GOTO full_setup
IF "%choice%"=="6" GOTO end

ECHO Invalid choice. Please try again.
PAUSE
GOTO main_menu

:run_servers
ECHO.
ECHO  ==================== IMPORTANT =====================
ECHO   MAKE SURE YOUR REDIS SERVER (redis-server.exe)
ECHO   IS ALREADY RUNNING!
ECHO   Celery will not work without it.
ECHO  ==================================================
ECHO.
ECHO Starting servers in separate windows...
ECHO.
START "Tailwind CSS Watcher" cmd /k "python manage.py tailwind start"
START "Django Dev Server" cmd /k "python manage.py runserver"
START "Celery Worker" cmd /k "celery -A %PROJECT_NAME% worker -l info --pool=solo"
START "Celery Beat Scheduler" cmd /k "celery -A %PROJECT_NAME% beat -l INFO --scheduler django_celery_beat.schedulers:DatabaseScheduler"
ECHO.
ECHO All servers have been launched in new command prompt windows.
ECHO You can close this window now.
ECHO.
PAUSE
GOTO end

:run_servers_daphen
ECHO.
ECHO  ==================== IMPORTANT =====================
ECHO   MAKE SURE YOUR REDIS SERVER (redis-server.exe)
ECHO   IS ALREADY RUNNING!
ECHO   Celery will not work without it.
ECHO  ==================================================
ECHO.
ECHO Collecting static files...
python manage.py collectstatic --noinput
ECHO.
ECHO Starting servers in separate windows...
ECHO.
START "Daphne Server" cmd /k "daphne %PROJECT_NAME%.asgi:application --port 8000"
START "Celery Worker" cmd /k "celery -A %PROJECT_NAME% worker -l info --pool=solo"
START "Celery Beat Scheduler" cmd /k "celery -A %PROJECT_NAME% beat -l INFO --scheduler django_celery_beat.schedulers:DatabaseScheduler"
ECHO.
ECHO All servers have been launched in new command prompt windows.
ECHO You can close this window now.
ECHO.
PAUSE
GOTO end

:install_deps
ECHO.
ECHO --- Installing dependencies from requirements.txt ---
pip install -r requirements.txt
ECHO.
ECHO --- Dependencies installed successfully. ---
PAUSE
GOTO main_menu

:run_migrations
ECHO.
ECHO --- Running database migrations ---
python manage.py migrate
ECHO.
ECHO --- Migrations completed. ---
PAUSE
GOTO main_menu

:full_setup
ECHO.
ECHO --- Starting Full Setup ---
ECHO.
ECHO Step 1: Installing dependencies...
pip install -r requirements.txt
ECHO.
ECHO Step 2: Running database migrations...
python manage.py migrate
ECHO.
ECHO --- Full Setup Completed. ---
PAUSE
GOTO main_menu

:end
EXIT
